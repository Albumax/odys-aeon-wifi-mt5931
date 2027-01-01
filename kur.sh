#!/bin/bash
# Install the built driver on the tablet's SD card system, reload it N times (default 1) and check. Prints no names or addresses.
cd "$(dirname "$0")/../.."
tar -C linux/wifi/cikti -cf - mt5931.ko WIFI_RAM_CODE | bash araclar/g.sh "set -e; D=/lib/modules/7.2.9-aeon/updates; mkdir -p \$D /lib/firmware/mt5931 /tmp/w; tar -C /tmp/w -xmf -; mv /tmp/w/mt5931.ko \$D/; mv /tmp/w/WIFI_RAM_CODE /lib/firmware/mt5931/; rmdir /tmp/w; depmod 7.2.9-aeon; sync; dmesg -C
for i in \$(seq ${1:-1}); do rmmod mt5931 2>/dev/null || true; modprobe mt5931; sleep 6; a=\$(sed -n 's/.*adres=//p' /etc/modprobe.d/aeon-wifi.conf); [ \"\$(cat /sys/class/net/wlan0/address)\" = \"\$a\" ] && echo \"\$i: wlan0 var, adres dogru, \$(nmcli -t -f CHAN dev wifi list | wc -l) ag\"; done
dmesg | grep -iE 'timeout|warn|bug:|oops|error|fail' | tail -8" 100
