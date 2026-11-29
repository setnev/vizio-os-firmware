# ViziOS root filesystem privacy patch

The patch adds two exact-name overrides to the staged `etc/hosts` immediately before Vizio measures the root directory and builds `rootfs.ext2`. On a resolver that consults this file, each name resolves to IPv4 loopback `127.0.0.1` or IPv6 loopback `::1`. Explicit trailing-dot spellings are included. A connection using these answers goes to the local device, where a local listener could still receive it. [Vizio assembly script](../../source/build-recipes/vizios/build_gpl_fw.sh)

| Name | Evidence for including it |
| --- | --- |
| `control2.tvinteractive.tv` | Vizio's ACR code supplies this default control-service host. Researchers observed the domain in earlier Vizio TV traffic. The default can be overridden. Release source (`source/libACR/relink_instructions/platformIf/platformIf/base/AcrPlatformIf.hpp`) · [PETS measurements](https://web.cs.ucdavis.edu/~zubair/files/smarttv-tracking-pets2020.pdf#page=25) |
| `tiles.springserve.com` | SpringServe documents the host for connected-TV display tile requests. Vizio announced a SpringServe Tiles integration for its Home screen. Whether this particular TV contacts the host directly is unverified. [SpringServe Tiles](https://springserve.atlassian.net/wiki/spaces/SSD/pages/3537305609/Tiles) · [Vizio announcement](https://platformplus.vizio.com/news/vizio-leverages-springserve-tiles-to-enhance-content-discovery-and-user-experiences-on-the-home-screen) |

## Apply to a build copy

From this directory, set `platform_dir` to an unpacked copy of the ViziOS GPL release containing `build_gpl_fw.sh`. The model-family archive embeds this release as `VIZIOS/ViziOS-GPL_5586_FUR9.1.tar.gz`. Apply the integration once to that copy, then use the vendor's build recipe. Python 3 runs on the Linux build host or in the build container.

```bash
patch --directory="$platform_dir" --fuzz=0 -p1 < build-gpl-hosts.patch
install -m 0644 stage_hosts.py "$platform_dir/stage_hosts.py"
```

The hook uses the absolute root staging directory. It opens each directory component without following symlinks, rejects linked and special hosts files, and atomically replaces the regular file only when entries change. It retains unrelated entries and comments, removes conflicting instances of the two names from existing IPv4 and IPv6 alias lists, and preserves staging ownership, mode, timestamps and extended attributes on a rewrite. Byte-identical retries retain the inode. If the file is missing, the hook starts it with standard localhost records so reverse loopback lookup remains `localhost`. [Integration patch](build-gpl-hosts.patch) · [Staging helper](stage_hosts.py)

## Verified behavior

Run `python3 verify_rootfs.py` on this host. It applies the patch to the archived assembly script, runs the patched packaging section on a temporary fixture with Vizio's size calculation and `fakeroot-sysv`/`mke2fs` arguments, verifies the ext2 with `e2fsck`, and reads its hosts file back with `debugfs`. The resolver test runs in a private network and filesystem namespace. [Regression test](verify_rootfs.py)

Both names resolved exclusively to loopback for explicit IPv4 and IPv6 lookups, including case variants and absolute spellings. Unrelated fixture addresses, aliases sharing an overridden line, and a subdomain retained their mappings. A separate test with Vizio's release ARM loader and libc under QEMU confirmed the address results. Both tests used `hosts: files`. [ARM resolver transcript](arm-resolver-test.txt)

The ext2 retained the test file's mode and mtime. Its user extended attribute survived staging. On this host, the vendor's image command omitted that attribute from both the patched file and an untouched control file. Deployment-specific labels or attributes need verification in the production packaging environment.

The fixture exercises filesystem assembly and name lookup. The retail Home process's resolver order, mounts, cached tiles, server-side ad insertion, and use of these domains remain unknown. A runtime replacement for `/etc/hosts`, a private DNS implementation, a different endpoint, or ads embedded in a video stream can bypass the effect of these two overrides. The test did not install an image on the TV.
