"""Install two exact-name resolver overrides into an unpacked ViziOS rootfs."""

import argparse
from contextlib import ExitStack
import ipaddress
import os
from pathlib import Path
import secrets
import stat


NAMES = (b"tiles.springserve.com", b"control2.tvinteractive.tv")
ALIASES = {alias for name in NAMES for alias in (name, name + b".")}
DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
LOCALHOST = b"127.0.0.1 localhost\n::1 localhost ip6-localhost ip6-loopback\n"


def remove_overridden_aliases(line):
    # Preserve unrelated rows byte for byte, including comments and line endings.
    row = line.rstrip(b"\r\n")
    fields_part, comment_start, comment = row.partition(b"#")
    fields = fields_part.split()
    if len(fields) < 2 or not any(alias.lower() in ALIASES for alias in fields[1:]):
        return line
    try:
        ipaddress.ip_address(fields[0].decode("ascii"))
    except ValueError:
        return line

    indent = fields_part[: len(fields_part) - len(fields_part.lstrip())]
    remaining = [alias for alias in fields[1:] if alias.lower() not in ALIASES]
    if remaining:
        fields_part = b"\t".join([fields[0]] + remaining)
        return indent + fields_part + (b" " if comment_start else b"") + comment_start + comment + line[len(row):]
    if comment_start:
        return indent + comment_start + comment + line[len(row):]
    return b""


def updated_hosts(original):
    kept = b"".join(remove_overridden_aliases(line) for line in original.splitlines(True))
    newline = b"\r\n" if original.partition(b"\n")[0].endswith(b"\r") else b"\n"
    if kept and not kept.endswith((b"\n", b"\r")):
        kept += newline
    # glibc's files lookup treats the trailing-dot form as a distinct spelling.
    rows = [address + b" " + name + b" " + name + b"."
            for name in NAMES for address in (b"127.0.0.1", b"::1")]
    return kept + newline.join(rows) + newline


def write_hosts(etc_fd):
    try:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            src_fd = os.open("hosts", flags | os.O_NOATIME, dir_fd=etc_fd)
        except PermissionError:
            src_fd = os.open("hosts", flags, dir_fd=etc_fd)
        original = os.fdopen(src_fd, "rb")
    except FileNotFoundError:
        original = None

    with ExitStack() as stack:
        if original is not None:
            stack.enter_context(original)
            old = os.fstat(original.fileno())
            if not stat.S_ISREG(old.st_mode) or old.st_nlink != 1:
                raise ValueError("expected a regular, single-link etc/hosts")
            data = original.read()
        else:
            data = b""
        desired = updated_hosts(LOCALHOST if original is None else data)
        if desired == data:
            return

        name = ".hosts-" + secrets.token_hex(12)
        tmp_fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=etc_fd)
        try:
            with os.fdopen(tmp_fd, "wb") as output:
                output.write(desired)
                output.flush()
                if original is None:
                    os.fchmod(tmp_fd, 0o644)
                else:
                    tmp_stat = os.fstat(tmp_fd)
                    if (tmp_stat.st_uid, tmp_stat.st_gid) != (old.st_uid, old.st_gid):
                        os.fchown(tmp_fd, old.st_uid, old.st_gid)
                    os.fchmod(tmp_fd, stat.S_IMODE(old.st_mode))
                    attrs = set(os.listxattr(original.fileno()))
                    for key in set(os.listxattr(tmp_fd)) - attrs:
                        os.removexattr(tmp_fd, key)
                    for key in attrs:
                        os.setxattr(tmp_fd, key, os.getxattr(original.fileno(), key))
                    os.utime(tmp_fd, ns=(old.st_atime_ns, old.st_mtime_ns))
            os.replace(name, "hosts", src_dir_fd=etc_fd, dst_dir_fd=etc_fd)
        finally:
            try:
                os.unlink(name, dir_fd=etc_fd)
            except FileNotFoundError:
                pass


def stage(root):
    if not root.is_absolute() or len(root.parts) < 2 or ".." in root.parts:
        raise ValueError("supply the absolute path to the staging directory")
    with ExitStack() as stack:
        fd = os.open("/", DIRECTORY)
        stack.callback(os.close, fd)
        host_root = os.fstat(fd)
        for part in root.parts[1:]:
            fd = os.open(part, DIRECTORY, dir_fd=fd)
            stack.callback(os.close, fd)
        if os.path.samestat(os.fstat(fd), host_root):
            raise ValueError("the host root is not a staging directory")
        try:
            etc_fd = os.open("etc", DIRECTORY, dir_fd=fd)
        except FileNotFoundError:
            os.mkdir("etc", 0o755, dir_fd=fd)
            etc_fd = os.open("etc", DIRECTORY, dir_fd=fd)
        stack.callback(os.close, etc_fd)
        write_hosts(etc_fd)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging_root", type=Path)
    args = parser.parse_args()
    try:
        stage(args.staging_root)
    except (OSError, ValueError) as error:
        parser.exit(1, "Unable to stage etc/hosts: {}\n".format(error))
