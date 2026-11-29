#!/bin/bash
# set -x
set -e

PLATFORM_ROOT=/platform
SNAPDIR=$PLATFORM_ROOT/out
TARGET=mtk5586

GREEN=$(printf "\033[1;32m")
NORMAL=$(printf "\033[0m")

SNAPS_LIST=(
"sysroot"
"rootfs"
"storaged"
)

APPS_LIST=(
"storaged"
)

mkdir -p $SNAPDIR
cd $PLATFORM_ROOT

for snap_name in "${SNAPS_LIST[@]}" ; do
  snap_home=$snap_name

  pushd $snap_home
  echo "${GREEN}Building $snap_name...${NORMAL}"
  env -i \
    LANG=$LANG \
    LANGUAGE=$LANGUAGE \
    LC_ALL=$LC_ALL \
    SNAP=$SNAP \
    SNAP_NAME=$SNAP_NAME \
    SNAP_APP_VERSION=1.0 \
    HOME=$HOME \
    PATH=$PATH \
    TARGET=$TARGET \
    SOC_GROUP=MTK24 \
    build_release=$build_release \
    VIZIO_SYSROOT_DIR=$VIZIO_SYSROOT_DIR \
    SNAPCRAFT_BUILD_ENVIRONMENT=host \
    /snap/bin/snapcraft
  snapFile=`find -name "*.snap"`
  cp ${snapFile} $SNAPDIR/
  popd

  if [[ $snap_name == "sysroot" ]] ; then
    mkdir -p ${SNAPDIR}
    rm -rf $VIZIO_SYSROOT_DIR
    pushd ${SNAPDIR}
    unsquashfs -no -d ./sysroot $(find $SNAPDIR/ -name "sysroot*.snap")
    popd
  fi
done

mkdir -p ${SNAPDIR}/${TARGET}

unsquashfs -no -d ${SNAPDIR}/${TARGET}/rootfs ${SNAPDIR}/rootfs_1.0_armhf.snap
pushd ${SNAPDIR}/${TARGET}/rootfs
SIZE_KB=$(du -sk . | awk '{print $1}')
ROOTFS_SIZE_KB=$(( SIZE_KB * 12 / 10 ))  # add 20% headroom
fakeroot-sysv /bin/bash -c " \
  chown  -R 0:0 . && \
  mke2fs -E root_owner=0:0 -O ^64bit -d . -b 1k -m 0 -r 1 -t ext2 ../rootfs.ext2 ${ROOTFS_SIZE_KB}k"
popd
rm -rf ${SNAPDIR}/${TARGET}/rootfs

for app in "${APPS_LIST[@]}"; do \
  shopt -s nullglob
  cp ${SNAPDIR}/vizio-app-${app}_* ${SNAPDIR}/${TARGET}/
done

tar -czf ViziOS.tar.gz -C ${SNAPDIR}/${TARGET} .

rm -rf $SNAPDIR/${TARGET}
