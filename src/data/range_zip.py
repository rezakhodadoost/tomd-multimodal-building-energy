"""A bounded random-access HTTPS reader for a ZIP archive.

Never accept a server's full-file response to a range request.
"""
import io
import re
from collections import OrderedDict
from urllib.request import Request, urlopen


class RangeReader(io.RawIOBase):
    def __init__(self, url, max_bytes, block_size=4 * 1024 * 1024):
        super().__init__()
        if not url.startswith("https://") or max_bytes < 1:
            raise ValueError("Require HTTPS and a positive download budget.")
        self.url = url
        self.budget = max_bytes
        self.block_size = block_size
        self.transferred = 0
        self.position = 0
        self.size = None
        self.etag = None
        self.cache = OrderedDict()
        self._get(0, 0)

    def _get(self, start, end):
        count = end - start + 1
        if self.transferred + count > self.budget:
            raise ValueError("Download budget exceeded; no full-archive fallback.")
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        if self.etag and not self.etag.startswith("W/"):
            headers["If-Match"] = self.etag
        with urlopen(Request(self.url, headers=headers), timeout=45) as response:
            if response.status != 206:
                raise ValueError(f"Expected HTTP 206; got {response.status}. Not downloading full ZIP.")
            if not response.geturl().startswith("https://"):
                raise ValueError("Non-HTTPS redirect rejected.")
            if response.headers.get("Content-Encoding", "identity") != "identity":
                raise ValueError("Unexpected content encoding.")
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
            if not match:
                raise ValueError("Missing or invalid Content-Range.")
            lower, upper, total = map(int, match.groups())
            if (lower, upper) != (start, end) or total <= end:
                raise ValueError("Unexpected Content-Range bounds.")
            if self.size is not None and total != self.size:
                raise ValueError("Archive size changed during download.")
            new_etag = response.headers.get("ETag")
            if self.etag is not None and new_etag != self.etag:
                raise ValueError("Archive ETag changed during download.")
            self.size = total
            self.etag = new_etag
            content = response.read(count + 1)
            self.transferred += len(content)
            if len(content) != count:
                raise ValueError("Incorrect range response length.")
            return content

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            pos = offset
        elif whence == io.SEEK_CUR:
            pos = self.position + offset
        elif whence == io.SEEK_END:
            pos = self.size + offset
        else:
            raise ValueError("Invalid seek mode.")
        if pos < 0:
            raise ValueError("Negative seek.")
        self.position = pos
        return pos

    def readinto(self, buffer):
        end = min(self.size, self.position + len(buffer))
        written = 0
        while self.position < end:
            index = self.position // self.block_size
            start = index * self.block_size
            if index not in self.cache:
                self.cache[index] = self._get(start, min(start + self.block_size, self.size) - 1)
                if len(self.cache) > 4:
                    self.cache.popitem(last=False)
            block = self.cache[index]
            self.cache.move_to_end(index)
            offset = self.position - start
            count = min(len(block) - offset, end - self.position)
            buffer[written:written + count] = block[offset:offset + count]
            written += count
            self.position += count
        return written
