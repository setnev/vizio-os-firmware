# How to build firmware

1. Create a new folder

```
    mkdir -p release && cd release
```

2. Unpack sources into current folder

```
    tar xf ../ViziOS-GPL.tar.gz
```

3. Build docker image

```
    docker build -f Dockerfile.gpl --tag gpl $(pwd)
```

4. Run docker container to complete build

```
    docker run -v $(pwd):/platform gpl /bin/bash /platform/build_gpl_fw.sh
```

# Build environment

1. OS version - ubuntu 20.04

2. Docker version - 24.0.6, build ed223bc

3. Bash version - 5.0.17(1)-release (x86_64-pc-linux-gnu)

4. Tar version - 1.30

5. sudo apt-get install jq
   sudo apt-get install make
   sudo apt-get install make-guile

# Artifacts

Built firmware will be saved into ViziOS.tar.gz which
will be located in */platform* folder and include

* storaged.snap

* rootfs.ext2
