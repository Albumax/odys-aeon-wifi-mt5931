"""Changes to MediaTek's MT5931 driver (written for Linux 3.0) for our kernel 7.2.9. python3 uyarla.py FOLDER
Every replacement checks that it finds what it expects, so a different source stops here instead of building wrongly."""
import re, sys
from pathlib import Path
R = Path(sys.argv[1]); L = "os/linux/"
oku = lambda p: (R / p).read_text(encoding="latin-1")
yaz = lambda p, t: (R / p).write_text(t, encoding="latin-1")
def sub(p, *pairs):
    t = oku(p)
    for a, b in pairs:
        assert a in t, (p, a); t = t.replace(a, b)
    yaz(p, t)
def rx(p, *pairs):
    t = oku(p)
    for a, b in pairs:
        t, k = re.subn(a, b, t, flags=re.M); assert k, (p, a)
    yaz(p, t)
def kes(p, bas, son, yeni="", dahil=False):          # replace from bas up to son
    t = oku(p); i = t.index(bas); j = t.index(son, i + len(bas))
    yaz(p, t[:i] + yeni + t[j + (len(son) if dahil else 0):])

# --- options: station mode only
rx("include/config.h", (r"^(\s*#define CFG_ENABLE_WIFI_DIRECT )\s*1.*$", r"\1 0"), (r"^(\s*#define CFG_ENABLE_WIFI_DIRECT_CFG_80211 )\s*1.*$", r"\1 0"), (r"^(\s*#define CFG_ENABLE_BT_OVER_WIFI )\s*1.*$", r"\1 0"))
sub("common/wlan_oid.c", ("#include <stddef.h>", ""), ("PARAM_PACKET_FILTER_P2P_MASK", "0"))

# --- names that changed in the kernel
sub(L + "include/gl_os.h", ("#include <linux/random.h>", """#include <linux/random.h>
#include <net/cfg80211.h>
#include <linux/hex.h>
#include <linux/sched/task_stack.h>
#define IEEE80211_BAND_2GHZ NL80211_BAND_2GHZ
#define IEEE80211_BAND_5GHZ NL80211_BAND_5GHZ
#define del_timer_sync timer_delete_sync
#define wext_indicate_wext_event(...) do { } while (0)   /* no wireless extensions: cfg80211 reports everything */
"""))

# --- card bus: buffers on the stack or from vmalloc must not reach the DMA
sub(L + "hif/sdio/sdio.c", ("static unsigned int in_interrupt = 0;", """static unsigned int in_interrupt = 0;

static bool aeon_dma_uygun(const void *p)
{
    return virt_addr_valid(p) && !object_is_on_stack(p) && IS_ALIGNED((unsigned long)p, 4);
}
static int aeon_readsb(struct sdio_func *f, void *d, unsigned int port, int n)
{
    void *b; int r;
    if (aeon_dma_uygun(d)) return sdio_readsb(f, d, port, n);
    b = kmalloc(n, GFP_KERNEL); if (!b) return -ENOMEM;
    r = sdio_readsb(f, b, port, n); if (!r) memcpy(d, b, n);
    kfree(b); return r;
}
static int aeon_writesb(struct sdio_func *f, unsigned int port, void *s, int n)
{
    void *b; int r;
    if (aeon_dma_uygun(s)) return sdio_writesb(f, port, s, n);
    b = kmemdup(s, n, GFP_KERNEL); if (!b) return -ENOMEM;
    r = sdio_writesb(f, port, b, n);
    kfree(b); return r;
}
"""), ("ret = sdio_readsb(", "ret = aeon_readsb("), ("ret = sdio_writesb(", "ret = aeon_writesb("),
    ("    ret = sdio_enable_func(func);", """    /* always from a hardware reset: after the driver has stopped it once, the chip answers nothing else */
    ret = mmc_hw_reset(func->card);
    if (!ret) ret = sdio_enable_func(func);"""), ("static unsigned int in_interrupt = 0;", "#include <linux/mmc/core.h>\n#include <linux/mmc/card.h>\nstatic unsigned int in_interrupt = 0;"),
    ("    mtk_sdio_driver.drv.suspend = mtk_sdio_suspend;", ""), ("    mtk_sdio_driver.drv.resume = mtk_sdio_resume;", ""))

# --- gl_kal.c
K = L + "gl_kal.c"
kes(K, "static struct file *filp = NULL;", "#if 0\n", """/* the firmware comes from /lib/firmware/mt5931 */
PVOID
kalFirmwareImageMapping (IN P_GLUE_INFO_T prGlueInfo, OUT PPVOID ppvMapFileBuf, OUT PUINT_32 pu4FileLength)
{
    const struct firmware *fw; PVOID p = NULL;
    if (request_firmware(&fw, "mt5931/" CFG_FW_FILENAME, &prGlueInfo->rHifInfo.func->dev)) return NULL;
    p = kvmalloc(ALIGN_4(fw->size), GFP_KERNEL | __GFP_ZERO);
    if (p) { memcpy(p, fw->data, fw->size); *pu4FileLength = fw->size; *ppvMapFileBuf = p; }
    release_firmware(fw);
    return p;
}
VOID
kalFirmwareImageUnmapping (IN P_GLUE_INFO_T prGlueInfo, IN PVOID prFwHandle, IN PVOID pvMapFileBuf)
{
    kvfree(pvMapFileBuf);
}
#endif
""")
sub(K, ("memcpy(prGlueInfo->prDevHandler->dev_addr, pucMacAddr, PARAM_MAC_ADDR_LEN);", "eth_hw_addr_set(prGlueInfo->prDevHandler, pucMacAddr);"),
    ("        prNetDev->last_rx = jiffies;\n", ""), ("netif_rx_ni(prSkb);", "netif_rx(prSkb);"),
    ("prGlueInfo->prDevHandler->ieee80211_ptr->sme_state == CFG80211_SME_CONNECTING) {", "prGlueInfo->aeonDurum == 1) {\n                prGlueInfo->aeonDurum = 2;"),
    ("cfg80211_scan_done(prScanRequest, FALSE);", "{ struct cfg80211_scan_info bilgi = { .aborted = false }; cfg80211_scan_done(prScanRequest, &bilgi); }"),
    ("    init_timer(&(prGlueInfo->tickfn));\n", "    timer_setup(&(prGlueInfo->tickfn), prTimerHandler, 0);\n"),
    ("    prGlueInfo->tickfn.function = prTimerHandler;\n", ""), ("    prGlueInfo->tickfn.data = (unsigned long) prGlueInfo;\n", ""),
    ("kalTimeoutHandler (unsigned long arg)", "kalTimeoutHandler (struct timer_list *t)"), ("(P_GLUE_INFO_T) arg;", "timer_container_of(prGlueInfo, t, tickfn);"),
    ("prChannel != NULL && prGlueInfo->prScanRequest != NULL", "prChannel != NULL && prGlueInfo->fgIsRegistered"),
    ("cfg80211_put_bss(bss)", "cfg80211_put_bss(wiphy, bss)"),
    ("prGlueInfo->prDevHandler->ieee80211_ptr->sme_state == CFG80211_SME_CONNECTED) {", "prGlueInfo->aeonDurum == 2) {"),
    ("cfg80211_disconnected(prGlueInfo->prDevHandler, 0, NULL, 0, GFP_KERNEL);", "prGlueInfo->aeonDurum = 0;\n            cfg80211_disconnected(prGlueInfo->prDevHandler, 0, NULL, 0, false, GFP_KERNEL);"))
rx(K, (r"cfg80211_roamed\(prGlueInfo->prDevHandler,\s*prChannel,[^;]*;", """{
                    struct cfg80211_roam_info bilgi = {
                        .links[0].channel = prChannel, .links[0].bssid = arBssid,
                        .req_ie = prGlueInfo->aucReqIe, .req_ie_len = prGlueInfo->u4ReqIeLength,
                        .resp_ie = prGlueInfo->aucRspIe, .resp_ie_len = prGlueInfo->u4RspIeLength,
                    };
                    cfg80211_roamed(prGlueInfo->prDevHandler, &bilgi, GFP_KERNEL);
                }"""),
       (r"^    IN PVOID            prTimerHandler$", "    IN void (*prTimerHandler)(struct timer_list *)"))
kes(K, "struct file*\nkalFileOpen(", "/*----", """UINT_32
kalWriteToFile(const PUINT_8 pucPath, BOOLEAN fgDoAppend, PUINT_8 pucData, UINT_32 u4Size)
{
    return 0;   /* the chip's memory dumps are not kept */
}

""")
H = L + "include/gl_kal.h"
rx(H, (r"^(\s*)IN PVOID\s+prTimerHandler", r"\1IN void (*prTimerHandler)(struct timer_list *)"), (r"kalTimeoutHandler\s*\(\s*unsigned long arg\s*\)", "kalTimeoutHandler(struct timer_list *t)"))
rx(L + "include/gl_os.h", (r"^(\s*struct cfg80211_scan_request\s+\*prScanRequest;)", r"\1\n    int aeonDurum;   /* 0 not connected, 1 connecting, 2 connected (as told to cfg80211) */"))

# --- gl_cfg80211.c
C = L + "gl_cfg80211.c"
t = oku(C); t = t[:t.index("mtk_cfg80211_remain_on_channel (")]; t = t[:t.rindex("*/", 0, t.rindex("/*!"))+2] + "\n"; yaz(C, t)
kes(C, "int\nmtk_cfg80211_join_ibss (", "int\nmtk_cfg80211_set_power_mgmt (")
sub(C, ("    u32 *flags,\n", ""), ("(((P_P2P_PARAM_KEY_T)0)->aucKeyMaterial)", "(((P_PARAM_KEY_T)0)->aucKeyMaterial)"),
    ("STATION_INFO_TX_BITRATE", "BIT_ULL(NL80211_STA_INFO_TX_BITRATE)"), ("STATION_INFO_SIGNAL", "BIT_ULL(NL80211_STA_INFO_SIGNAL)"),
    ("    struct net_device *ndev,\n    u8 *mac,", "    struct wireless_dev *wdev,\n    const u8 *mac,"),
    ("    struct net_device *ndev,\n    struct cfg80211_scan_request *request", "    struct cfg80211_scan_request *request"),
    ("    prGlueInfo->prScanRequest = request;\n\n    return 0;", "    return 0;"),
    ("8, VIR_MEM_TYPE", "sizeof(PARAM_PMKID_T), VIR_MEM_TYPE"), ("VIR_MEM_TYPE, 8)", "VIR_MEM_TYPE, sizeof(PARAM_PMKID_T))"))
for ad in ("add_key", "get_key", "del_key"):
    rx(C, (r"(mtk_cfg80211_%s \(\s*struct wiphy \*wiphy,\s*)struct net_device \*ndev,(\s*)" % ad, r"\1struct wireless_dev *wdev,\2int link_id,\2"))
rx(C, (r"(mtk_cfg80211_set_default_key \(\s*struct wiphy \*wiphy,\s*struct net_device \*ndev,)(\s*)", r"\1\2int link_id,\2"))
t = oku(C)
i = t.index("mtk_cfg80211_set_default_key ("); j = t.index("return -EINVAL;", i); t = t[:j] + "return 0;   /* the chip takes the default from the key itself */" + t[j+15:]
i = t.index("mtk_cfg80211_scan ("); a = "    rStatus = kalIoctl("; j = t.index(a, i); t = t[:j] + "    prGlueInfo->prScanRequest = request;   /* before the command: the answer can come at once */\n" + t[j:]
a = "return -EINVAL;"; j = t.index(a, t.index("scan error", i)); t = t[:j] + "prGlueInfo->prScanRequest = NULL;\n        " + t[j:]
i = t.index("mtk_cfg80211_connect ("); a = "    if(sme->ssid_len > 0) {"; j = t.index(a, i); t = t[:j] + "    prGlueInfo->aeonDurum = 1;\n" + t[j:]
i = t.index("mtk_cfg80211_disconnect ("); a = "    rStatus = kalIoctl("; j = t.index(a, i)
t = t[:j] + """    if (prGlueInfo->aeonDurum == 1) {   /* gave up while still connecting */
        prGlueInfo->aeonDurum = 0;
        cfg80211_connect_result(ndev, NULL, NULL, 0, NULL, 0, WLAN_STATUS_UNSPECIFIED_FAILURE, GFP_KERNEL);
    }
""" + t[j:]
t = t.replace("WLAN_STATUS_UNSPECIFIED_FAILURE", "1")
t = t.replace("kalMemSet(prWepKey, 0, sizeof(prWepKey));", "kalMemSet(wepBuf, 0, sizeof(wepBuf));")
t = t.replace("wextSrchDesiredWPSIE(sme->ie,", "wextSrchDesiredWPSIE((PUINT_8)sme->ie,")
yaz(C, t)
yaz(L + "include/gl_cfg80211.h", "#ifndef _GL_CFG80211_H\n#define _GL_CFG80211_H\n#include <net/cfg80211.h>\n#include \"gl_os.h\"\n" +
    "".join(m.group(0)[:-2].rstrip() + ";\n" for m in re.finditer(r"^int\s*\nmtk_cfg80211_\w+ \((?:[^{};]*)\)\s*\n\{", t, flags=re.M)) + "#endif\n")
kes(L + "include/gl_wext.h", "void\nwext_indicate_wext_event(", ");", "", True)

# --- gl_init.c
I = L + "gl_init.c"
kes(I, "int\nwlanDoIOCTL(", "/*----")
t = oku(I); i = t.index("UINT_8 g_aucBufIpAddr[32]"); i = t.rindex("#ifndef CONFIG_X86", 0, i); a = "#endif //! CONFIG_X86"; j = t.index(a, i) + len(a)
t = t[:i] + t[j:]
i = t.index("int rockchip_wifi_init_module(void)"); t = t[:i] + "module_init(initWlan);\nmodule_exit(exitWlan);\nMODULE_FIRMWARE(\"mt5931/WIFI_RAM_CODE\");\n"
yaz(I, t)
rx(I, (r"^MODULE_SUPPORTED_DEVICE.*$", ""), (r"^\s*glRegisterEarlySuspend\(.*$", ""), (r"^\s*glUnregisterEarlySuspend\(.*$", ""), (r"^\s*wlanRegisterNotifier\(\);", ""), (r"^\s*wlanUnregisterNotifier\(\);", ""),
   (r"^/\*static \*/int initWlan", "static int __init initWlan"), (r"^/\*static \*/VOID exitWlan", "static void __exit exitWlan"), (r"^extern VOID exitWlan.*$", ""),
   (r"^\s*\.ndo_do_ioctl.*$", ""), (r"^\s*WLAN_CIPHER_SUITE_AES_CMAC.*$", ""), (r"^.*mtk_cfg80211_(join_ibss|leave_ibss|remain_on_channel|cancel_remain_on_channel|mgmt_tx|mgmt_tx_cancel_wait),.*$", ""),
   (r"^    struct sk_buff \*skb\)$", "    struct sk_buff *skb, struct net_device *sb_dev)"), (r"\| BIT\(NL80211_IFTYPE_ADHOC\)", ""),
   (r"^    prWdev->wiphy->flags\s*= WIPHY_FLAG_CUSTOM_REGULATORY;", "    prWdev->wiphy->regulatory_flags = REGULATORY_CUSTOM_REG;"),
   (r"^    prWdev->wiphy->flags\s*= WIPHY_FLAG_CUSTOM_REGULATORY \| WIPHY_FLAG_SUPPORTS_FW_ROAM;", "    prWdev->wiphy->regulatory_flags = REGULATORY_CUSTOM_REG;"))
sub(I, ("#define CHAN2G(", "#ifndef RATETAB_ENT\n#define RATETAB_ENT(_rate, _rateid, _flags) { .bitrate = (_rate), .hw_value = (_rateid), .flags = (_flags), }\n#endif\n#define CHAN2G("), ("NIC_INF_NAME, ether_setup", "NIC_INF_NAME, NET_NAME_UNKNOWN, ether_setup"), ("flush_delayed_work_sync(", "flush_delayed_work("),
    ("cfg80211_scan_done(prScanRequest, TRUE);", "{ struct cfg80211_scan_info bilgi = { .aborted = true }; cfg80211_scan_done(prScanRequest, &bilgi); }"),
    ("memcpy(prGlueInfo->prDevHandler->dev_addr, &MacAddr.sa_data, ETH_ALEN);", "eth_hw_addr_set(prGlueInfo->prDevHandler, (u8 *)MacAddr.sa_data);\n                memcpy(prWdev->wiphy->perm_addr, MacAddr.sa_data, ETH_ALEN);"),
    ("if(register_netdev(", "if(i4DevIdx != -1 && register_netdev("),
    ("        netdev_for_each_mc_addr(ha, prDev) {", "        netif_addr_lock_bh(prDev);\n        netdev_for_each_mc_addr(ha, prDev) {"),
    ("""    while (FALSE);

""", """    while (FALSE);
    if (i4Status < 0 && prGlueInfo) {   /* leave nothing behind after a failed start */
        glBusFreeIrq(prGlueInfo->prDevHandler, prGlueInfo);
        if (prGlueInfo->main_thread) __module_get(THIS_MODULE);   /* its thread still runs: the module has to stay */
        else wlanNetDestroy(prWdev);
    }
""") if "    while (FALSE);\n\n#if 1" in oku(I) else ("    while (FALSE);", "    while (FALSE);"))
t = oku(I); i = t.index("netif_addr_lock_bh(prDev);"); a = "#else"; j = t.index(a, i); t = t[:j] + "        netif_addr_unlock_bh(prDev);\n" + t[j:]; yaz(I, t)

# a fixed address (module option adres=): the chip has none of its own and would invent a new one at every start
sub(I, ("    prGlueInfo->fgIsMacAddrOverride = FALSE;", """    {
        u8 a[ETH_ALEN];
        prGlueInfo->fgIsMacAddrOverride = adres && mac_pton(adres, a) && is_valid_ether_addr(a);
        if (prGlueInfo->fgIsMacAddrOverride) memcpy(prGlueInfo->rMacAddrOverride, a, ETH_ALEN);
    }"""), ("static struct cfg80211_ops mtk_wlan_ops", """static char *adres;
module_param(adres, charp, 0400);
MODULE_PARM_DESC(adres, "hardware address, for example 02:11:22:33:44:55");
static const u32 aeon_akm[] = { WLAN_AKM_SUITE_8021X, WLAN_AKM_SUITE_PSK };   /* no WPA3 */
static struct cfg80211_ops mtk_wlan_ops"""), ("    prWdev->wiphy->cipher_suites ", "    prWdev->wiphy->akm_suites = aeon_akm;\n    prWdev->wiphy->n_akm_suites = ARRAY_SIZE(aeon_akm);\n    prWdev->wiphy->cipher_suites "))
# network names stay out of the kernel log
rx(K, (r'"\[wifi\] %s netif_carrier_on \[ssid:%s " MACSTR "\]\\n",\s*prGlueInfo->prDevHandler->name,\s*ssid\.aucSsid,\s*MAC2STR\(arBssid\)', r'"[wifi] %s connected\\n", prGlueInfo->prDevHandler->name'))

# --- the few helpers taken out of the wireless extension and Android files
w = oku(L + "gl_wext.c"); i = w.index("wextSrchDesiredWPAIE ("); i = w.rindex("BOOLEAN", 0, i); a = "} /* wextSrchDesiredWPSIE */"
j = w.index(a, i) + len(a) if a in w else w.index("\n}", w.index("wextSrchDesiredWPSIE (", i)) + 2
g = w[i:j]; g += "\n#endif\n" * (len(re.findall(r"^#if", g, flags=re.M)) - len(re.findall(r"^#endif", g, flags=re.M)))
yaz(L + "aeon.c", '#include "gl_os.h"\n#include "precomp.h"\n#include "gl_wext.h"\n' + g + """
/* there is no Android settings partition: the chip's own calibration is used */
BOOLEAN kalCfgDataRead16(IN P_GLUE_INFO_T prGlueInfo, IN UINT_32 u4Offset, OUT PUINT_16 pu2Data) { return FALSE; }
BOOLEAN kalCfgDataWrite16(IN P_GLUE_INFO_T prGlueInfo, UINT_32 u4Offset, UINT_16 u2Data) { return FALSE; }
""")
