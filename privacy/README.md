# Build the MT5586 ACR service with recognition disabled

[disable-acr.patch](disable-acr.patch) adds the CMake option `DISABLE_ACR` to the FUR9.2 ACR source. On the MT5586 HAL target, the option builds a foreground `inscape_acr` executable that waits for signals. The release's launcher starts the service as `./inscape_acr -l 0`. The new executable accepts that invocation, consumes the service's two user signals, and exits successfully on SIGTERM.

The stock executable initializes the hardware abstraction and platform interface, then constructs `AcrTopLevel`. That constructor creates both capture modules, their fingerprinting modules, and the networking module. In the disabled build, the program's only dynamic dependency is libc. The patched target does not load `libACR.so`, start capture, or register a local ACR control socket. The behavior of other TV services that expect that socket is untested. This patch covers only calls routed through this executable. Stock main (`source/libACR/relink_instructions/platforms/mtk/mtk5586hal/src/main.cpp`) · Stock startup graph (`source/libACR/relink_instructions/modules/topLevel/AcrTopLevel.cpp`)

## Reproduce the ARM component

Run these commands from this directory in Bash. They unpack the compiler and the ACR source into a new temporary directory on the project volume. Keeping the toolchain and source there requires several GiB. The final install step stages the component under `stage/bin`.

```bash
project_dir=$(pwd -P)
release_dir="$project_dir/../source/5586L_FUR9.2"
work_dir=$(mktemp -d -p "$project_dir" acr-build.XXXXXXXX)
mkdir "$work_dir/toolchain"
tar -xf "$release_dir/tools/vizio_toolchain-2.50-50af9fb.tar.gz" -C "$work_dir/toolchain"
tar -xf "$release_dir/ACR/libACR.tar.xz" -C "$work_dir"
patch --directory="$work_dir/libACR/relink_instructions" --fuzz=0 -p1 < "$project_dir/disable-acr.patch"
cmake -S "$work_dir/libACR/relink_instructions" -B "$work_dir/arm" \
    -DDISABLE_ACR=ON -DPLATFORM=mtk5586hal -DCMAKE_BUILD_TYPE=MinSizeRel \
    -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=arm \
    -DCMAKE_C_COMPILER="$work_dir/toolchain/bin/arm-linux-gnueabihf-clang" \
    -DCMAKE_CXX_COMPILER="$work_dir/toolchain/bin/arm-linux-gnueabihf-clang++"
cmake --build "$work_dir/arm" --target inscape_acr
cmake --install "$work_dir/arm" --prefix "$work_dir/stage"
readelf -h -l -d "$work_dir/stage/bin/inscape_acr"
```

The [built ARM executable](armhf/inscape_acr) is a 12,840-byte ARM EABI5 hard-float position-independent executable. Its interpreter is `/lib/ld-linux-armhf.so.3`, and its SHA-256 is `dcd549f2a08340d317af9291fd3bb657f0a404db4b47e29f7005e8a33939549c`.

### Staged component

The [ARM component directory](armhf) contains the four files from a clean install. The local staging layout follows the vendor component's use of the CMake binary directory. The TV's retail filesystem path remains unverified.

| File | Permissions | Purpose |
| --- | --- | --- |
| `inscape_acr` | 0755 | Disabled foreground service |
| `start-inscape_acr.sh` | 0755 | Vendor launcher. Run it with the component directory as its working directory. |
| `libTheseusInscapeInterface.so` | 0755 | Original ARM hard-float client library for callers of the local ACR interface. |
| `VERSION` | 0644 | `MTK5586-4.1.0155`, the version generated from the vendor prefix and source release. |

Both the launcher and client library match the vendor files byte for byte. The client remains available to its callers. With a cold-start disabled service, a status request through the unmodified client returned its published `LSII_SOCKET_ERROR` and preserved the caller's response pointer in an isolated host test. The stock source also skips opening its socket on a cold start with REST disabled. The privacy prototype omits the separate readiness announcement used by the stock service. Stock client (`source/libACR/relink_instructions/common/theseusIf/libTheseusInscapeInterface.c`) · Stock readiness and socket handling (`source/libACR/relink_instructions/modules/theseus/AcrTheseus.cpp`)

## Verification

The patch applied without fuzz to the publisher's `ACR/libACR.tar.xz` (SHA-256 `477dc65535270593cb90c60a7af8eddd1b722239617b09a53ab305355ec8adf0`). Both the host and release ARM compilers built the `inscape_acr` target. On the host, a syscall trace of the staged executable opened the loader cache and libc, waited for SIGUSR1 and SIGUSR2, and exited with status 0 after SIGTERM. The trace recorded zero socket calls, device opens, or ioctls.

The included ARM executable also passed the signal sequence under QEMU user-mode emulation with the vendor's loader and libc. The guest trace showed the loader searching for libc, the signal waits, and exit status 0. It recorded zero device ioctls, sockets, connects, or sends. Image assembly, TV startup, and interoperability with the TV's other services remain untested.

In a second clean native install, executing the staged vendor launcher from `stage/bin` started its child as `./inscape_acr -l 0`. The child consumed SIGUSR1 and SIGUSR2 and exited successfully on SIGTERM. Its waiting launcher then exited with status 0. In a separate invocation, sending SIGTERM only to the launcher terminated the shell and left the child running until signaled directly.
