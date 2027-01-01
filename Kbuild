# MT5931 for the Odys Aeon: station mode only (no Wi-Fi Direct, no Bluetooth over Wi-Fi, no wireless extensions)
ccflags-y := -DLINUX -DMT5931 -DCFG_SUPPORT_WAPI=0 -DCFG_SUPPORT_XLOG=0 -DCFG_SUPPORT_AEE=0 -D_HIF_SDIO=1 -DRSSI_ENHANCE=0 -DDBG=0
ccflags-y += -I$(src)/os -I$(src)/os/linux/include -I$(src)/os/linux/hif/sdio/include -I$(src)/include -I$(src)/include/nic -I$(src)/include/mgmt
ccflags-y += -ferror-limit=0 -Wno-error -Wno-unused -Wno-date-time -Wno-missing-prototypes -Wno-missing-declarations -Wno-implicit-fallthrough -Wno-enum-conversion -Wno-pointer-sign -Wno-misleading-indentation
obj-m := mt5931.o
aeon-c := dump wlan_lib wlan_oid wlan_bow
aeon-n := nic nic_tx nic_rx nic_pwr_mgt cmd_buf que_mgt nic_cmd_event
aeon-l := gl_init gl_kal gl_cfg80211 gl_rst aeon
aeon-m := ais_fsm aaa_fsm assoc auth bss cnm cnm_timer cnm_mem hem_mbox mib privacy rate rlm rlm_domain rlm_obss rlm_protection rsn saa_fsm scan scan_fsm sec_fsm swcr roaming_fsm
mt5931-y := $(patsubst %,common/%.o,$(aeon-c)) $(patsubst %,nic/%.o,$(aeon-n)) $(patsubst %,os/linux/%.o,$(aeon-l)) $(patsubst %,mgmt/%.o,$(aeon-m)) os/linux/hif/sdio/arm.o os/linux/hif/sdio/sdio.o
