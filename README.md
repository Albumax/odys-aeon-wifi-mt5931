# MediaTek MT5931 Wi-Fi on Linux 7.2.9

Ports MediaTek's MT5931 SDIO Wi-Fi driver from **Linux 3.0 to Linux 7.2.9**. Measured on the Odys Aeon tablet: 22-30 Mbit/s, 2.4 GHz, WPA2.

The other MT5931 repositories we found on GitHub (January 2027) still use the vendor's 3.0 kernel. If you have another device with this chip, such as an RK3066 or RK3188 TV stick, this port may be a useful start; it has only been tested on our tablet.

## Quick start

On a Linux PC (or WSL), with [odys-aeon-kernel](https://github.com/Albumax/odys-aeon-kernel) cloned next to this folder:

```sh
bash wifi-ekle.sh                     # build only, result in wifi-hazir/
sudo bash wifi-ekle.sh /mnt/card      # build and install into a mounted SD card
bash wifi-ekle.sh root@ADDRESS        # build and install over SSH
```

The script downloads the kernel and the original driver from their public homes, applies the port, builds the module and installs it. The required packages are listed at the top of the script.

The full ported source is also available as the branch [`mt5931-linux-7.2`](https://github.com/Albumax/linux-rockchip/tree/mt5931-linux-7.2/drivers/net/wireless/mt5931) in our fork of linux-rockchip.

## Files

| File | Purpose |
|---|---|
| `uyarla.py` | The port itself. Every replacement checks the text it expects, so a different source stops instead of building wrongly |
| `Kbuild` | Station mode only: no Wi-Fi Direct, no Bluetooth over Wi-Fi, no wireless extensions |
| `wifi-ekle.sh` | Download, port, build, install |
| `aeon-wifi-guc*`, `50-aeon-wifi-guc` | Power saving off while the screen is on: latency drops from 61 ms to 2 ms |
| `hiz.py` | Speed test |

## Good to know

- The chip has no address of its own. Without the module option `adres=02:...` it invents a new one at every start.
- After the driver has been unloaded the chip only wakes up again with a hardware reset, which the port performs.
- WPA3 is not supported.
- **Firmware:** our tablet uses `WIFI_RAM_CODE` from its own Android (V1.0.4). The script installs the version from the Rockchip tree, which also connected in a short test on the tablet. To use your own, set `YAZILIM=/path/WIFI_RAM_CODE`.

## Credit

Original driver and firmware: **MediaTek**, published in Rockchip's kernel tree, [linux-rockchip](https://github.com/linux-rockchip/linux-rockchip) (branch `mirror/stable-3.0`). This repository holds only our porting work; the full ported source lives in our fork, with the original history and notices intact.

---

Part of the [Odys Aeon project](https://github.com/Albumax/odys-aeon).

## License

GPL-2.0. Files with their own license header keep it. No warranty; use at your own risk.
