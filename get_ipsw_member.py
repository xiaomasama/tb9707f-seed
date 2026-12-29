#!/usr/bin/env python3
"""Fetch one stored member of a remote zip/IPSW using HTTP Range requests."""
import io
import sys
import urllib.request
import zipfile

URL, MEMBER, OUT = sys.argv[1:4]
UA = {'User-Agent': 'curl/8'}


class HttpFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url
        self.pos = 0
        self.buf = b''
        self.buf_start = 0
        req = urllib.request.Request(url, method='HEAD', headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers['Content-Length'])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        if whence == 0:
            self.pos = off
        elif whence == 1:
            self.pos += off
        elif whence == 2:
            self.pos = self.size + off
        else:
            raise ValueError(whence)
        return self.pos

    def readinto(self, b):
        n = len(b)
        if self.pos >= self.size:
            return 0
        n = min(n, self.size - self.pos)
        if not (self.buf_start <= self.pos and self.pos + n <= self.buf_start + len(self.buf)):
            start = self.pos
            length = max(32 << 20, n)
            end = min(self.size - 1, start + length - 1)
            req = urllib.request.Request(self.url, headers={**UA, 'Range': f'bytes={start}-{end}'})
            with urllib.request.urlopen(req, timeout=180) as r:
                self.buf = r.read()
            self.buf_start = start
        off = self.pos - self.buf_start
        chunk = self.buf[off:off + n]
        b[:len(chunk)] = chunk
        self.pos += len(chunk)
        return len(chunk)

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        out = bytearray(n)
        got = self.readinto(out)
        return bytes(out[:got])


f = HttpFile(URL)
z = zipfile.ZipFile(f)
info = z.getinfo(MEMBER)
print('member', info.filename, info.file_size, info.compress_size, info.compress_type, flush=True)
with z.open(info) as src, open(OUT, 'wb') as dst:
    total = 0
    while True:
        chunk = src.read(32 << 20)
        if not chunk:
            break
        dst.write(chunk)
        total += len(chunk)
        print('downloaded', total, flush=True)
print('done', OUT, total, flush=True)
