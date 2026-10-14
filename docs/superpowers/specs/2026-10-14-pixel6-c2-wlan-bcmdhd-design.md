# Pixel 6 – Phase C.2: WLAN mit bcmdhd (Design)

Stand 2026-10-14 · Roadmap C (WLAN/BT) · baut auf C.1 (`pcie-gs101`, Link Gen2 x1) auf.
Vorgeschichte: Spike `docs/wlan/2026-10-14-c2-brcmfmac-spike.md` (brcmfmac verworfen).

## 1. Ziel und Umfang

**Ziel:** WLAN im Alltag – Verbindung über NetworkManager/Phosh, stabiler Datenverkehr.

**C.2 umfasst:**
- WPA2-PSK, WPA3-SAE und WPA2/3-Mischbetrieb, Firmen-WLAN (802.1X/EAP über wpa_supplicant).
- Scan, Verbindungsaufbau, Roaming in der Firmware, DHCP/DNS über NetworkManager.
- Treiber laden/entladen ohne Neustart, Chip dabei stromlos.

**Nicht in C.2:** Hotspot/AP (C.2b), Bluetooth (C.3), Suspend/Runtime-PM des Chips, Wake-Pin
(`wl_host_wake`), ASPM/L1-Substates, Firmware-Coredump/SSSR, 6 GHz-Feinheiten, P2P/NAN.

## 2. Ausgangslage

- **C.1:** `pcie-gs101` bringt PCIe1 (HSI2) hoch, Regler `wlan_en` (gpp14-2), `vdd085_pcie1`,
  `vdd18_pcie1`; Ab Boot an; Aus/An per unbind/bind getestet. INTx über geteilte SPI 509.
- **Spike (brcmfmac):** Link trägt FW-Download, IOCTLs, Scan, WPA2-Verbindung. Firmware-Protokoll
  20.x weicht an vielen Stellen von brcmfmac ab (Bericht). Alle DMA-Puffer < 4 GB funktionierten.
- **Bootloader** füllt `/chosen/config`: `wlan_mac1` (echte MAC), `sku` = `GB7N6`
  (bcmdhd-Tabelle → `ROW`); `/chosen/plat` stage 6, major 1.
- **Firmware aus Stock** (Android 17 `CP3A.261005.002.A1`): `fw_bcmdhd.bin` (20.101.91),
  `bcmdhd.cal_ROW`, `bcmdhd_clm.blob_ROW` (und `bcmdhd.cal`, `bcmdhd_clm.blob`) in
  `stock/fw-wlan-bt/`.
- **MR !9368** (Pixel 6a): bcmdhd als Out-of-tree-Modul im Kernel-APKBUILD, aber mit importiertem
  Samsung-PCIe-Treiber (5400 Zeilen) und doppelt belegtem WLAN_EN – beides übernehmen wir nicht.

## 3. Architektur

### 3.1 Treiberquelle und Bau

- **Quelle:** Google `kernel/google-modules/wlan/bcmdhd/bcm4389`, Zweig
  **`android17-6.18-gs101`**, Commit **`3c27c64da28d46fdf0298e0956381cf6fac5d83d`**
  (2026-05-15) – passt zur Android-17-Firmware und zu einem 6.18-Kernel.
- **Bereitstellung:** deterministischer `git archive --format=tar.gz`-Tarball dieses Commits als
  lokale Quelle im Kernel-Paketverzeichnis (googlesource-Archive liefern bei jedem Abruf eine
  andere Prüfsumme). Lokale Kopie unter `quellen/bcmdhd4389-a17/` (gitignored).
- **Bau:** Unterpaket **`linux-postmarketos-gs101-bcmdhd`** des Kernelpakets; `build()` baut nach
  dem Kernel `make -C $builddir M=<bcmdhd> modules` → `bcmdhd4389.ko` nach
  `/lib/modules/<ver>/extra/`. Kernel und Modul entstehen immer gemeinsam.
- **Eigener Patch auf bcmdhd** (`0001-bcmdhd-…` im Paket): Build-Schalter (3.2), Anpassungen an
  Kernel 7.3, Strom über die Kompatibilitätsschicht (3.4). Kein `-Werror`.
- **Kernel-Config:** `BRCMFMAC` aus (Spike entfernt), `CFG80211=m` bleibt.

### 3.2 Build-Schalter (Kbuild-Variablen/Defines)

- An: `CONFIG_BCMDHD=m`, `CONFIG_BCMDHD_PCIE=y`, `CONFIG_BCM4389=y`, Google-Pfad
  (`CONFIG_SOC_GOOGLE` als Make-Variable und als `-D`), `DHD_OF_SUPPORT`, `DHD_LINUX_STD_FW_API`,
  `SUPPORT_MULTIPLE_NVRAM/CLMBLOB`, `GET_CUSTOM_MAC_ENABLE`, `SUPPORT_LINKDOWN_RECOVERY`,
  `DHD_SET_PCIE_DMA_MASK_FOR_GS101` (36 Bit, siehe 3.6).
- Aus: `DHD_COREDUMP`/`DHD_SSSR_COREDUMP`, `CONFIG_BCMDHD_OOB_HOST_WAKE`, `DHD_PCIE_RUNTIMEPM`,
  `CONFIG_BROADCOM_WIFI_RESERVED_MEM`, `CONFIG_WLAN_TRACKER`, `WL_WIRELESS_EXT`,
  `WAKEUP_KSOFTIRQD_POST_NAPI_SCHEDULE` (nicht exportiertes `raise_softirq`).
- Was sich beim Bau als zwingend abhängig erweist, wird im Plan als Ruling entschieden.

### 3.3 Kompatibilitätsschicht in `pcie-gs101`

bcmdhd ruft sieben Funktionen des Samsung-RC-Treibers. `pcie-gs101` stellt sie in einer neuen
Datei **`pcie-gs101-exynos.c`** bereit (`EXPORT_SYMBOL_GPL`), Prototypen wie in Googles
`include/linux/exynos-pci-noti.h` und `exynos-pci-ctrl.h` (beide Header kommen in den Kernelbaum;
in `exynos-pci-ctrl.h` wird die Bedingung `IS_ENABLED(CONFIG_PCI_EXYNOS_GS)` durch
`IS_ENABLED(CONFIG_PCIE_GS101)` ersetzt, sonst fehlen bcmdhd die Prototypen).
Kanal `ch` = 1 ist unsere einzige Instanz; andere Kanäle → `-ENODEV`.

| Funktion | Verhalten |
|---|---|
| `exynos_pcie_pm_resume(ch)` | Ist der Controller aus: Regler an, Link aufbauen (C.1-Ablauf `host_init`), Bus neu scannen → Endgerät erscheint. Ist er an: nichts tun, 0. |
| `exynos_pcie_pm_suspend(ch)` | Geräte unter dem Root-Port entfernen, Link aus, Regler aus (C.1-Ablauf `host_deinit`). Schon aus: 0. |
| `exynos_pcie_l1_exit(ch)` | 0 (kein ASPM/L1SS). |
| `exynos_pcie_rc_l1ss_ctrl(enable, id, ch)` | ohne Wirkung (kein L1SS). |
| `exynos_pcie_register_event(reg)` / `_deregister_event(reg)` | genau ein Abonnent; Ereignisse `LINKDOWN` (IRQ1 Link-Abbruch) und `CPL_TIMEOUT` (IRQ2) werden per Workqueue an dessen Rückruf gemeldet. |
| `exynos_pcie_register_dump(ch)` | ELBI/PCS/PHY-Status ins Kernel-Log (wie debugfs `regs`). |

- An/Aus läuft über **dieselben Abläufe wie unbind/bind in C.1**, ausgeführt in einer eigenen
  Workqueue mit Warten auf Abschluss und unter einer Sperre – so kann bcmdhd sie auch aus
  Pfaden aufrufen, die selbst an einem PCI-Gerät unter unserem Bus hängen, ohne Verklemmung.
- Zustandslogik (an/aus, idempotent, Abonnent) als reine Funktionen in `pcie-gs101-seq.c`,
  KUnit-getestet; die Hardware-Aufrufe bleiben im Treiber.
- C.1-Verhalten ohne bcmdhd bleibt gleich (Ab Boot an).

### 3.4 Strom und Device Tree

- **WLAN_EN gehört allein `pcie-gs101`** (Regler `wlan_en`). bcmdhd bekommt kein GPIO.
- DT: Unterknoten von `&pcie_1` `wlan { compatible = "android,bcmdhd_wlan"; ch-num = <1>; }`
  ohne `wl_reg_on`/`wl_host_wake`.
- bcmdhd-Patch in `dhd_custom_google.c`: `dhd_wlan_init_gpio()` akzeptiert fehlendes
  `wl_reg_on`; `dhd_wlan_power(1)` tut nichts (Strom kommt mit `pm_resume` über
  `set_carddetect(1)`), `dhd_wlan_power(0)` ruft `exynos_pcie_pm_suspend(ch)`. Damit ist der Chip
  nach `rmmod` stromlos und nach `modprobe` frisch gestartet.

### 3.5 Firmware, NVRAM, MAC, Netzwerk

- **Paket `firmware-google-oriole-wlan`** (lokal, privat, nicht veröffentlichen): Dateien aus
  `stock/fw-wlan-bt/` nach `/lib/firmware/`: `fw_bcmdhd.bin`, `bcmdhd.cal_ROW`, `bcmdhd.cal`,
  `bcmdhd_clm.blob_ROW`, `bcmdhd_clm.blob`. Prüfsummen im APKBUILD.
- bcmdhd wählt NVRAM/CLM über `/chosen/config/sku` → `ROW`; MAC aus `/chosen/config/wlan_mac1`
  (`MACADDR_PROVISION_ENFORCED`).
- **Gerätepaket:** `modules-load.d` lädt `bcmdhd4389` (keine Gerätetabelle → kein Autoload);
  NetworkManager-Konfiguration ignoriert `p2p-dev-*`, `aware_nmi*`, `wlan1`; Gerätepaket hängt
  von `linux-postmarketos-gs101-bcmdhd` und `firmware-google-oriole-wlan` ab.
- Aufräumen: `/etc/modprobe.d/brcmfmac-aus.conf` und `/lib/firmware/brcm/brcmfmac4389c1-*` vom
  Gerät entfernen.

### 3.6 DMA-Maske

bcmdhd setzt für gs101 eine 36-Bit-Maske; Puffer über 4 GB (RAM ab `0x8_8000_0000`) gehen dann
direkt an den Chip. Ob HSI2 (S2MPU, Adressbreite) diese erreicht, ist ungeprüft (Spike: nur
< 4 GB). **Vorgehen:** mit 36 Bit starten; zeigt der Datentest PCIe-Fehler oder Firmware-Traps,
Rückfall auf 32 Bit (ein Schalter im bcmdhd-Patch) und S2MPU-Untersuchung als eigenes Thema.

## 4. Fehlerbehandlung

- **Firmware-Trap:** bcmdhd erkennt ihn und setzt den Chip selbst zurück (FLR/Neustart des
  Treibers); gelingt das nicht, hilft `rmmod`/`modprobe` (Chip stromlos dank 3.4).
- **Link-Abbruch/Completion-Timeout:** `pcie-gs101` meldet über `register_event`; bcmdhd
  entscheidet (Linkdown-Recovery). `pcie-gs101` selbst stellt den Link weiterhin nicht automatisch
  wieder her (wie C.1).
- **Fehlende Firmware/NVRAM:** Modul lädt, `wlan0` erscheint nicht, klare Meldung im Log;
  kein Hänger.
- **Notschalter:** `blacklist bcmdhd4389` in `/etc/modprobe.d/`; `pcie-gs101` läuft dann wie C.1.

## 5. Tests und Abnahme

**Ohne Gerät**
- KUnit (arm64-QEMU, wie C.1): Zustandslogik der Kompatibilitätsschicht – resume/suspend
  idempotent, falscher Kanal, Abonnent an/ab, Ereignis ohne Abonnent; vorhandene C.1-Tests grün.
- Bau von Kernel + `bcmdhd4389.ko` ohne Fehler; Warnungen in `pcie-gs101` keine.

**Auf dem Gerät (RAM-Boot, dann Flashen nach Freigabe)**
1. `modprobe bcmdhd4389` → Firmware 20.101.91 lädt, `wlan0` mit MAC aus `wlan_mac1`.
2. Scan zeigt Netze auf 2,4 und 5 GHz.
3. WPA2-PSK („WLAN-B“): Verbindung, DHCP, DNS, Ping.
4. **Datenverkehr:** 100-MB-Download ohne Abbruch, Durchsatz notiert; Firefox lädt Seiten;
   10 min Dauerverkehr ohne Firmware-Trap.
5. WPA3-SAE und Firmen-WLAN, soweit Netze verfügbar (sonst als offen vermerkt).
6. 10× `rmmod`/`modprobe`: jedes Mal `wlan0` zurück, Verbindung wieder da, Regler nach `rmmod` aus.
7. Strom: verbunden im Leerlauf, Display aus (wie bisherige Messungen).
8. Rückschritte: Display an/aus, UFS-Lesen/Schreiben, Neustart (A/B-Merker), Ausschalten.

## 6. Risiken

- **Portierung auf 7.3:** 6.18-Stand ist nah, einzelne API-Änderungen (cfg80211, netdev, timer)
  sind wahrscheinlich – im Patch, je Fehler ein Ruling.
- **36-Bit-DMA/S2MPU:** siehe 3.6.
- **Aufrufkontexte der Kompatibilitätsschicht:** bcmdhd ruft `pm_resume/suspend` aus Probe/Remove
  und Fehlerpfaden – daher Workqueue + Warten (3.3).
- **Firmware-Rechte:** Blobs nur privat, nicht in öffentliche Repos (Paket bleibt lokal).
- **Rootfs/Kernel-Gleichstand:** Modul liegt im Kernelpaket-Unterpaket – immer zusammen
  installieren und booten.

## 7. Rückweg

Kernel ohne bcmdhd-Unterpaket (r32-Stand) bzw. `blacklist bcmdhd4389`; Firmware-Paket
deinstallieren. C.1-Funktion bleibt unberührt.
