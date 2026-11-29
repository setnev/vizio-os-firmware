"""Exercise the patched ViziOS packaging step in a temporary directory on Linux."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RECIPE = HERE.parents[1] / "source/build-recipes/vizios/build_gpl_fw.sh"
RESOLVER_CHECK = """
import socket
def answers(name, family):
    return {entry[4][0] for entry in socket.getaddrinfo(name, 443, family, socket.SOCK_STREAM)}
for name in ('tiles.springserve.com', 'control2.tvinteractive.tv'):
    for spelling in (name, name.upper(), name + '.'):
        assert answers(spelling, socket.AF_INET) == {'127.0.0.1'}
        assert answers(spelling, socket.AF_INET6) == {'::1'}
assert answers('localhost', socket.AF_INET) == {'127.0.0.1'}
assert answers('localhost', socket.AF_INET6) == {'::1'}
assert socket.gethostbyaddr('127.0.0.1')[0] == 'localhost'
assert socket.gethostbyaddr('::1')[0] == 'localhost'
"""


def lookup_in_namespace(hosts, nsswitch, extra=""):
    subprocess.run([
        "bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr",
        "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
        "--proc", "/proc", "--dev", "/dev", "--dir", "/etc",
        "--ro-bind", hosts, "/etc/hosts", "--ro-bind", nsswitch, "/etc/nsswitch.conf",
        "/usr/bin/python3", "-c", RESOLVER_CHECK + extra,
    ], check=True)


def apply_helper(path, success=True):
    result = subprocess.run([sys.executable, HERE / "stage_hosts.py", path], capture_output=True)
    assert (result.returncode == 0) == success, (path, result.stderr)


def check_paths(work):
    canary = work / "outside"
    canary.mkdir()
    (canary / "hosts").write_bytes(b"unchanged\n")
    cases = work / "paths"
    cases.mkdir()
    (cases / "linked-root").symlink_to(canary)
    apply_helper(cases / "linked-root", False)
    apply_helper(cases / "linked-root" / "deeper", False)
    for kind in ("linked-etc", "linked-hosts", "hardlink", "fifo", "directory"):
        root = cases / kind
        root.mkdir()
        if kind == "linked-etc":
            (root / "etc").symlink_to(canary)
        else:
            (root / "etc").mkdir()
            h = root / "etc/hosts"
            if kind == "linked-hosts":
                h.symlink_to(canary / "hosts")
            elif kind == "hardlink":
                os.link(canary / "hosts", h)
            elif kind == "fifo":
                os.mkfifo(h)
            else:
                h.mkdir()
        apply_helper(root, False)
    assert (canary / "hosts").read_bytes() == b"unchanged\n"


def verify(work):
    nsswitch = work / "nsswitch.conf"
    nsswitch.write_text("hosts: files\n")
    clean = work / "clean"
    clean.mkdir()
    apply_helper(clean)
    assert (clean / "etc/hosts").stat().st_mode & 0o777 == 0o644
    lookup_in_namespace(clean / "etc/hosts", nsswitch)
    check_paths(work)

    # Run the same patch, hook, size calculation, fakeroot and image command as the release.
    shutil.copy2(RECIPE, work)
    shutil.copy2(HERE / "stage_hosts.py", work)
    subprocess.run(["patch", "--fuzz=0", "-p1", "-i", HERE / "build-gpl-hosts.patch"],
                   cwd=work, check=True)
    script = (work / RECIPE.name).read_text()
    section = script[script.index("pushd ${SNAPDIR}/${TARGET}/rootfs"):
                     script.index("popd\nrm -rf ${SNAPDIR}/${TARGET}/rootfs") + len("popd")]
    assert section.index("stage_hosts.py") < section.index("SIZE_KB=")
    root = work / "out/mtk5586/rootfs"
    (root / "etc").mkdir(parents=True)
    # Allocate enough directory space for ext2 metadata at the release's 20% headroom.
    (root / "padding").write_bytes(bytes(2 * 1024 * 1024))
    h = root / "etc/hosts"
    untouched = b"192.0.2.10\tpanel.fixture.test    alias.fixture.test  # original\r\n"
    h.write_bytes(
        b"127.0.0.1 localhost\r\n::1 localhost ip6-localhost\r\n" + untouched
        + b"192.0.2.48 tiles.springserve.COM keep.fixture.test # retain comment\r\n"
        + b"2001:db8::48 keep.fixture.test CONTROL2.TVINTERACTIVE.TV.\r\n"
        + b"192.0.2.49 x.tiles.springserve.com\r\n"
        + b"192.0.2.77 control2.tvinteractive.tv # old target only"
    )
    os.chmod(h, 0o640)
    os.setxattr(h, "user.privacy-test", b"preserve-me")
    os.utime(h, ns=(1600000000000000000, 1600000001000000000))
    shutil.copy2(h, h.with_name("hosts.stock"))
    original = h.stat()
    env = dict(os.environ, PLATFORM_ROOT=str(work), SNAPDIR=str(work / "out"), TARGET="mtk5586")
    subprocess.run(["bash", "-ec", section], env=env, cwd=work, check=True)
    changed = h.stat()
    assert (changed.st_mode, changed.st_uid, changed.st_gid, changed.st_mtime_ns) == (
        original.st_mode, original.st_uid, original.st_gid, original.st_mtime_ns)
    assert os.getxattr(h, "user.privacy-test") == b"preserve-me"
    before_retry = h.read_bytes()
    assert untouched in before_retry and b"# old target only" in before_retry
    apply_helper(root)
    assert h.stat().st_ino == changed.st_ino and h.read_bytes() == before_retry
    image = root.parent / "rootfs.ext2"
    subprocess.run(["e2fsck", "-fn", image], check=True)
    dumped = work / "from-image"
    subprocess.run(["debugfs", "-R", "dump /etc/hosts " + str(dumped), image], check=True)
    assert dumped.read_bytes() == before_retry
    metadata = subprocess.check_output(["debugfs", "-R", "stat /etc/hosts", image], text=True)
    assert "0640" in metadata and "mtime: 0x5f5e1001" in metadata
    def image_attrs(name):
        return subprocess.check_output(["debugfs", "-R", "ea_list /etc/" + name, image])
    assert image_attrs("hosts") == image_attrs("hosts.stock")
    lookup_in_namespace(dumped, nsswitch, """
assert answers('alias.fixture.test', socket.AF_INET) == {'192.0.2.10'}
assert answers('keep.fixture.test', socket.AF_INET) == {'192.0.2.48'}
assert answers('keep.fixture.test', socket.AF_INET6) == {'2001:db8::48'}
assert answers('x.tiles.springserve.com', socket.AF_INET) == {'192.0.2.49'}
""")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="vizio-rootfs-") as temporary:
        verify(Path(temporary))
    print("Staged ext2 image, local resolver, metadata, retry and path checks passed.")
