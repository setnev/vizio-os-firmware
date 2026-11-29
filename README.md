# Can we build a more private SmartCast TV? The onn. W4K43M-1030

**Can I put this on my TV to stop tracking or remove ads today? No.** We got some of the TV software running on a computer. We also changed one program that can recognize what you watch. We haven’t installed these changes on a W4K43M-1030. Whether its Home screen would show fewer ads is still an open question. The downloads here are for computer-based tests. Keep them off the TV’s USB update drive.

This project starts with two things anyone can download from VIZIO. One is the factory firmware update. Firmware is the built-in software that runs the TV. The other is source code, the instructions programmers use to build software for TVs that share its main chip. We used those instructions to build parts of the operating system. To recreate the whole SmartCast experience, we still need to know how this model drives its screen, starts the Home screen, and accepts and recovers from an owner-built update. [VIZIO factory update page](https://support.vizio.com/s/article/Firmware-Information-1359?language=en_US) · [VIZIO source release](https://github.com/opensource-vizio/5586L_FUR9.2_OpenSourceSoftware)

## What works so far?

| Question | In everyday terms | Technical result and evidence |
| --- | --- | --- |
| Can we stop the program that recognizes shows? | In a computer test, our replacement waited quietly until told to quit. It never opened a capture device or tried to send data. Other TV programs still need testing. | Automatic content recognition (ACR) can match samples of sound and picture to a show. We built the ARM service `inscape_acr` with `DISABLE_ACR=ON` and traced it in QEMU, a program that imitates a computer. [Patch and build steps](privacy/README.md) · [Trace](privacy/armhf-qemu.trace) |
| Can we block ads? | We made two internet names point back to the test device. One name is linked to viewing recognition. The other serves ad tiles. We haven’t seen what the real Home screen shows with this change. Ads already mixed into a video can still play. | The ARM system resolved `control2.tvinteractive.tv` and `tiles.springserve.com` to IPv4 and IPv6 loopback. This tests name lookup. The retail Home app’s use of these names is unknown. [Resolver tests](privacy/rootfs/README.md) · [Evidence for each ad surface](FINDINGS.md#where-ads-can-appear) |
| Does the software start? | Yes, on a simulated computer. We saw startup messages and the system log began recording. That test had no TV screen, speakers, or HDMI input. | The MediaTek family kernel (Linux 5.15.167) booted the edited ARM filesystem to the systemd multi-user target in QEMU. A separate test loaded a signed HDMI control module. [Boot log](build/mt5586_us_linux/boot-verification.txt) · [Driver tests](build/mt5586_us_linux/board-verification.txt) |
| Do we know which screen to drive? | The TV is sold with a 4K screen. The example settings we tested still select an 8K screen. A chip shared by many TVs cannot tell us which screen is wired to this one. | All three tested reference overlays retained `8K60_PANEL_32LANE`. The owner found no panel part number or main-board revision on the outside labels or in the usual menus. [Board results](build/mt5586_us_linux/board-verification.txt) · [Model evidence](FINDINGS.md#what-is-missing-from-a-retail-image) |

## Where the next contributor can pick up

**First, find a document that connects this exact retail model and board revision to its screen.** A parts list, service sheet, or manufacturer build record that names both would move the work forward. A build record that also names the panel settings would let us compare them with the reference files. Record the document, the model and revision it covers, and the relevant page or file. The user has already checked the outside labels and regular menus. [Hardware investigation](FINDINGS.md#what-is-missing-from-a-retail-image)

| What we still need | Why a TV owner cares | What a developer or AI can verify next |
| --- | --- | --- |
| Screen and board match | The TV needs the right instructions to light up the screen and show a picture. | Match a confirmed panel and board revision to the device tree, the file that describes the hardware to Linux. One driver, `mstar_fbdev_mi.ko`, lacks 48 kernel functions it needs. A second, `mdrv-graphic.ko`, loaded in QEMU but could not find `MTK-fb` and created no display device. Search for a model-matched configuration or driver provider before repeating those tests. [Driver audit](build/mt5586_us_linux/module-audit.json) · [Runtime results](build/mt5586_us_linux/board-verification.txt) |
| Retail software list | Parts of Linux start. We still need the Home screen and the software that connects viewing recognition, input selection, and sound. | Look for a retail integration manifest, the list of packages and startup rules for MG1359. Identify the Home package and where the retail system launches `inscape_acr`. Then the two privacy changes can be tested together. [Build findings](FINDINGS.md#advertising-and-image-assembly) |
| Owner install and recovery instructions | An owner needs a supported way to install their build and get a working TV back if it fails. | Find a manufacturer-documented install and stock restore procedure that applies to owner-built software on this model. The support page covers the factory USB update. An on-TV success claim needs a verified recovery route and actual tests of picture, HDMI, sound, viewing recognition, and Home ads. [Factory instructions](https://support.vizio.com/s/article/Firmware-Information-1359?language=en_US) |

## Exact versions for comparing results

| Item | Identifier |
| --- | --- |
| TV and version shown in its menu | onn. W4K43M-1030, Powered by VIZIO, `86.920.9.3-2` (owner report) |
| Public factory download | MG1359, `mg1359-86.920.9.3-2F.utv`. The file’s signed label ends in `2F`. Whether that file is identical to the installed version is unknown. [Manifest and SHA-256](manifest.json) |
| Public source | `5586L_FUR9.2.tar.gz`, build target `mt5586_us_linux`. The outer README says 5586F, the publisher lists 5586L, and the inner ViziOS package is labeled FUR9.1. Keep all three labels when comparing releases. [Source and checksums](FINDINGS.md#source-release) |
| Test setting | ARM programs and a virtual ARM machine under QEMU. Hardware-specific behavior on a retail W4K43M-1030 is unverified. [Detailed investigation](FINDINGS.md) |

## Repeat a check on a Linux computer

Run these commands from the top of a clone of this repository. No TV connection is needed.

**Check the two internet names.** This test builds a small sample of the TV filesystem and reads it back to check what addresses it returns. It needs Python 3, Bash, `bubblewrap` with unprivileged namespaces available, `patch`, `fakeroot` with `fakeroot-sysv`, and `e2fsprogs`. A successful run ends with “Staged ext2 image, local resolver, metadata, retry and path checks passed.”

```sh
python3 privacy/rootfs/verify_rootfs.py
```

**Identify the factory file.** Download VIZIO’s original file and keep its name. We tested this with Python 3 and `cryptography` 46.0.5. The inspector checks the signature using certificates carried in that file. It prints a fingerprint (SHA-256) so you can compare your copy against ours. We have not checked the signing chain against a separately trusted root certificate. If your file matches, `diff` prints nothing. [Factory file](https://cdn.vizio.com/misc/FW/MG1359/mg1359-86.920.9.3-2F.utv) · [Inspector](inspect_utv.py)

```sh
observed=$(mktemp)
python3 inspect_utv.py "$HOME/Downloads/mg1359-86.920.9.3-2F.utv" > "$observed" &&
  diff -u manifest.json "$observed"
```

**Rebuild the viewing-recognition replacement.** Download the publisher’s source archive first. The following commands check its fingerprint and unpack the paths used by the component guides. Then follow the ARM build steps. [Publisher and download](https://github.com/opensource-vizio/5586L_FUR9.2_OpenSourceSoftware) · [ACR build steps](privacy/README.md) · [Filesystem patch steps](privacy/rootfs/README.md)

```sh
archive="$HOME/Downloads/5586L_FUR9.2.tar.gz"
printf '%s  %s\n' '5bc7e3646fa6130ce8538cab26046427770560a7c5025d20de75ecb8a6234ea5' "$archive" | sha256sum -c - &&
  tar -xf "$archive" -C source &&
  tar -xf source/5586L_FUR9.2/ACR/libACR.tar.xz -C source
```

**Repeat the simulated boot.** The pre-release holds four large files. Use the GitHub CLI commands below from this checkout to put them in the directories used by the boot instructions. These are development files for a computer. [Development downloads](https://github.com/setnev/vizio-w4k43m-firmware/releases/tag/development-2026-11-29) · [QEMU boot commands and expected output](FINDINGS.md#full-kernel-and-filesystem-boot-test)

```sh
tag=development-2026-11-29
gh release download "$tag" -p 'ViziOS.tar.gz' -D build
gh release download "$tag" -p 'rootfs-development.ext2.gz' -p 'uImage' -p 'board-development.tar.gz' -D build/mt5586_us_linux
sha256sum -c build/SHA256SUMS
```

| Download | Which test uses it |
| --- | --- |
| `ViziOS.tar.gz` | The first build. Its filesystem contains the two name overrides. Booting this copy showed the missing startup file. [Filesystem check](build/verification.txt) |
| `rootfs-development.ext2.gz` | The edited filesystem that starts systemd in QEMU. The ACR replacement was built and tested separately. [Boot results](build/mt5586_us_linux/boot-verification.txt) |
| `uImage` | The earlier family kernel used in the filesystem boot instructions. |
| `board-development.tar.gz` | The later kernel and its 126 matching signed drivers. Use the kernel **inside this archive** for driver tests. [Kernel and driver hashes](build/mt5586_us_linux/board-verification.txt) |

When adding a result, record the file hash, the command, where it ran (computer, emulator, or TV), and what you actually observed. That lets the next contributor tell the difference between a simulated startup message and a picture on a real screen.
