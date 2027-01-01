#!/bin/bash
# In Debian (WSL): build the MT5931 module against our kernel. Source: the approved download plus our changes (uyarla.py). Never talks to the tablet.
set -uo pipefail
P=/mnt/c/Tools/odys-aeon; W=/root/aeon/mt5931; K=/root/aeon/linux-7.2.9; O=/root/aeon/build
rm -rf $W; mkdir -p $W; cp -r $P/indirilen/mt5931/depo/drivers/net/wireless/mt5931/. $W/; find $W -type f \( -name '*.c' -o -name '*.h' \) -exec sed -i 's/\r$//' {} +
cp $P/linux/wifi/Kbuild $W/Kbuild; rm -f $W/Makefile
[ -f $P/linux/wifi/uyarla.py ] && { python3 $P/linux/wifi/uyarla.py $W || exit 1; }
LLVM=-$(clang -dumpversion | cut -d. -f1)
make -C $K O=$O ARCH=arm LLVM=$LLVM LOCALVERSION= M=$W -k -Oline -j$(nproc) modules >$W/cikti.txt 2>&1; echo "cikis $?"
grep -cE "error:" $W/cikti.txt; grep -E "error:|undefined!" $W/cikti.txt | sed -E "s#$W/##; s#^(\./)+##" | sort -u | head -${1:-90}
ls -l $W/*.ko 2>/dev/null
