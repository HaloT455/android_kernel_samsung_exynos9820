#!/usr/bin/env python3
import base64
import gzip
import hashlib
import json
import pathlib
import struct
import subprocess
import sys

REPO = 'HaloT455/android_kernel_samsung_exynos9820'
BRANCH = 'alice-a51-ci-boot-pack-32567'
TEMPLATE_PATH = '.github/a51-boot/template.bin.gz'
BACKUP_SHA = 'f8c62516d6f88d54ce611fc3ebb8e1a16b13d26cffbf79ca099211ec6f8562a9'
TEMPLATE_SHA = '69be67f7ee741edd64850b83a85c841e1e709fbcf04d6bbc0aeadc17890ca654'
IMAGE_SHA = '195c2795a6417d4369fd6e231a4e0573796058da2436e211bb2f053534184153'
PARTITION_SIZE = 61865984
MARKER = b'SEANDROIDENFORCE'


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def header(data):
    require(data[:8] == b'ANDROID!' and len(data) >= 2048, 'Bad Android header')
    k, _, r, _, s, _, _, page, ver, _ = struct.unpack_from('<10I', data, 8)
    rec, ro, hs = struct.unpack_from('<IQI', data, 1632)
    d, _ = struct.unpack_from('<IQ', data, 1648)
    require((page, ver, hs, s, rec, ro, r, d) == (2048, 2, 1660, 0, 0, 0, 3251360, 135246), 'Unexpected A51 layout')
    return k, r, d, page


def align(n, p):
    return (n + p - 1) // p * p


def boot_id(kernel, ramdisk, dtb):
    sha = hashlib.sha1()
    for part in (kernel, ramdisk, b'', b'', dtb):
        sha.update(part)
        sha.update(struct.pack('<I', len(part)))
    return sha.digest().ljust(32, b'\0')


def prepare(path):
    b = pathlib.Path(path).read_bytes()
    require(digest(b) == BACKUP_SHA, 'Backup SHA256 differs; aborting')
    k, r, d, p = header(b)
    rp = p + align(k, p)
    dp = rp + align(r, p)
    end = dp + align(d, p)
    require(b[end:end + len(MARKER)] == MARKER and not any(b[end + len(MARKER):]), 'Unexpected footer')
    ramdisk, dtb = b[rp:rp+r], b[dp:dp+d]
    require(b[576:608] == boot_id(b[p:p+k], ramdisk, dtb), 'Original boot ID differs')
    t = b[:p] + ramdisk + dtb
    require(digest(t) == TEMPLATE_SHA, 'Template SHA256 differs')
    return gzip.compress(t, mtime=0)


def pack(template, image, output):
    t = gzip.decompress(pathlib.Path(template).read_bytes())
    require(digest(t) == TEMPLATE_SHA, 'Template SHA256 differs')
    _, r, d, p = header(t)
    require(len(t) == p+r+d, 'Unexpected template size')
    kernel = pathlib.Path(image).read_bytes()
    require(digest(kernel) == IMAGE_SHA and kernel[56:60] == b'ARM\x64', 'Image is not the pinned A51 build')
    h = bytearray(t[:p])
    ramdisk, dtb = t[p:p+r], t[p+r:]
    require(dtb[:4] == b'\xd7\xb7\xab\x1e', 'Unexpected DTB table')
    struct.pack_into('<I', h, 8, len(kernel))
    cmd = (h[64:576].split(b'\0', 1)[0] + b' ' + h[608:1632].split(b'\0', 1)[0]).split()
    require(cmd == [b'androidboot.selinux=permissive', b'androidboot.selinux=permissive', b'loop.max_part=7'], 'Unexpected command line')
    h[64:576] = b'loop.max_part=7'.ljust(512, b'\0')
    h[608:1632] = bytes(1024)
    h[576:608] = boot_id(kernel, ramdisk, dtb)
    data = bytes(h) + b''.join(x.ljust(align(len(x), p), b'\0') for x in (kernel, ramdisk, dtb)) + MARKER
    require(len(data) <= PARTITION_SIZE, 'Output exceeds original boot partition backup')
    nk, nr, nd, np = header(data)
    rp = np + align(nk, np)
    dp = rp + align(nr, np)
    require(data[np:np+nk] == kernel and data[rp:rp+nr] == ramdisk and data[dp:dp+nd] == dtb, 'Repack verification failed')
    require(data[576:608] == boot_id(kernel, ramdisk, dtb), 'Repack ID differs')
    pathlib.Path(output).write_bytes(data)
    print(f'{output}: {len(data)} bytes, SHA256 {digest(data)}')


def submit(backup):
    # Explicit user action: commits ONLY the template to the public branch.
    template = prepare(backup)
    payload = json.dumps({'message': 'A51: submit verified boot template for CI repack', 'branch': BRANCH, 'content': base64.b64encode(template).decode()})
    subprocess.run(['gh', 'api', '--method', 'PUT', f'repos/{REPO}/contents/{TEMPLATE_PATH}', '--input', '-', '--jq', '.commit.sha'], input=payload, text=True, check=True)
    print('Template submitted; GitHub Actions starts on the push.')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'prepare':
        pathlib.Path(sys.argv[3]).write_bytes(prepare(sys.argv[2]))
    elif len(sys.argv) == 5 and sys.argv[1] == 'pack':
        pack(*sys.argv[2:])
    elif len(sys.argv) == 3 and sys.argv[1] == 'publish-template':
        submit(sys.argv[2])
    else:
        raise SystemExit('Usage: pack.py prepare BACKUP TEMPLATE.gz | pack TEMPLATE.gz IMAGE boot.img | publish-template BACKUP')
