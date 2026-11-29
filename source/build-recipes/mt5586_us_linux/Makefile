SHELL :='/bin/bash'
JOBS  ?= $(shell cat /proc/cpuinfo |grep processor|wc -l)

ifneq ($(SET_TOP),true)
include ../../../build_eng/linux_entry.mk
else

export LINUX_ONLY := true
export TOP := .
MODEL_NAME := mt5586_us_linux
CUSTOMER   := vizio_linux
CHIP_TYPE  := mixed
THIS_ROOT      := $(abspath $(TOP))/sys_build/$(CUSTOMER)/$(MODEL_NAME)
MODEL_REGION := us
CHIP:=mt5873
IC_SETTING := mt5873
DTO_CHIP := mt5873
MTK_CHIP := mt5896
MTK_CHIP_FAMILY := merak
TARGET_BOARD_PLATFORM := $(CHIP)

export KERNEL_64BIT := false

ifeq "$(KERNEL_64BIT)" "false"
    export PRE_SORT_KO := true
endif

export COMPANY        := mediatek

export PCB := m1v1

export OPENBOX := true

ifndef MODEL
export MODEL          := mt5893_$(PCB)_us
endif

export TOOL_CHAIN = 10.2.1

export DIRECTFB_VERSION :=1.4.2

export ENABLE_CA9_NEON = true

ifndef THIRD_PARTY_APP_AS_NON_ROOT
export THIRD_PARTY_APP_AS_NON_ROOT := true
endif

ifndef SELinux_non_android
export SELinux_non_android := true
endif

export KERNEL_VER     ?= linux-5.15_13
export K515_BRINGUP   ?= true

export MMP_SUPPORT    := full

ifndef QUIET_HOT_BOOT
export QUIET_HOT_BOOT := true
endif

COMMON_DATA    := mt5873

ifndef LINUX_KERNEL_MODULE_SIGNATURE
    export LINUX_KERNEL_MODULE_SIGNATURE := true
    export KL_S_KO_KEY := $(THIS_ROOT)/KL_S_KO_Key_for_test.pem
endif

ifndef AVB_PURELINUX_ENABLE
export AVB_PURELINUX_ENABLE :=true
endif

ifndef HDMI_2_0_SUPPORT
export HDMI_2_0_SUPPORT := true
endif

export SUPPORT_1_5G_DRAM_ASYM := true

export PERFORMANCE_EX_KERNEL := true

include $(THIS_ROOT)/../common/gpu_definition.mak
include $(THIS_ROOT)/../customization/$(MODEL_NAME)/vizio_option.mak
export IS_ANDROID := n
export KERNELSPACE_BIT_LEN := 32
include $(THIS_ROOT)/../common/$(COMMON_DATA)/conf_file/mak/avb.mk

include $(abspath $(TOP)/build_eng/device.mk)
include $(THIS_ROOT)/../customization/$(MODEL_NAME)/vizio_option_post.mak

export

export VM_LINUX_ROOT := $(abspath $(TOP))
export OSS_SRC_ROOT  := $(abspath $(TOP)/oss/source)
export OSS_LIB_ROOT  := $(abspath $(TOP)/oss/library/gnuarm-$(TOOL_CHAIN)_neon_ca9)
export OSS_OUTPUT    := $(abspath $(TOP)/out/oss/$(MODEL_NAME))

export HDCP1X_SRC_DIR := $(abspath $(TOP))/security/mixed/hdcp1x/hdcp1x_ca
export HDCP2X_SRC_DIR := $(abspath $(TOP))/security/mixed/hdcp2x/hdcp2x_ca

export USE_SC_KO := true

.PHONY: all oss uboot kernel clean

all: oss uboot kernel

oss:$(addprefix oss_, $(OSS_LIST))

$(OSS_OUTPUT):
	mkdir -p $(OSS_OUTPUT)

$(addprefix oss_, $(OSS_LIST)): $(OSS_OUTPUT)
	OSS_ITEM=`echo $@ | sed 's/^oss_//'` ; \
	if [ -f $(OSS_SRC_ROOT)/$${OSS_ITEM}/Makefile ] ; then \
		make -C $(OSS_SRC_ROOT)/$${OSS_ITEM} BUILD_TARGET_OBJ_ROOT=$(OSS_OUTPUT)/$${OSS_ITEM} OSS_INFO_OUTPUT=$(OSS_OUTPUT)/info OSS_NOTICE_OUTPUT=$(OSS_OUTPUT)/notice; \
		make -C $(OSS_SRC_ROOT)/$${OSS_ITEM} install; \
	fi

oss_systemd: oss_selinux oss_libcap oss_util-linux

uboot:
	make -C $(TOP)/bootloader/mixed/u-boot-2019.04 MT5896_defconfig && \
	make -C $(TOP)/bootloader/mixed/u-boot-2019.04

kernel:
	make -f $(TOP)/kernel/mixed/build/mediatek.mk

clean:
	# for i in $(OSS_LIST); do \
	# 	if [ -f $(OSS_SRC_ROOT)/$$i/Makefile ] ; then \
	# 		make -C $(OSS_SRC_ROOT)/$$i  BUILD_TARGET_OBJ_ROOT=$(OSS_OUTPUT)/$$i clean; \
	# 	fi; \
	# done

	make -C $(TOP)/bootloader/mixed/u-boot-2019.04 clean

	rm -rfv $(TOP)/out/*

endif ### ($(SET_TOP),true)
