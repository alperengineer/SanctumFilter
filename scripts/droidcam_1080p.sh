#!/usr/bin/env bash
# DroidCam ve SanctumFilter kapalıyken sanal kamera boyutunu değiştirir.
set -euo pipefail
module_path=/sys/module/v4l2loopback_dc
# Aynı ayarı tekrar uygulamak için çalışan kamerayı kesmeye gerek yok.
if [[ -r "$module_path/parameters/width" && -r "$module_path/parameters/height" ]]; then
    current_width="$(cat "$module_path/parameters/width")"
    current_height="$(cat "$module_path/parameters/height")"
    if [[ "$current_width" == 1920 && "$current_height" == 1080 ]]; then
        echo 'Sanal kamera zaten 1920x1080 ayarlı. Modül yeniden yüklenmedi; mevcut bağlantı korundu.'
        echo 'Gerçek kare boyutunu ölçmek için: .venv/bin/python scripts/probe_camera.py --frames 30'
        exit 0
    fi
fi
if pgrep -x droidcam >/dev/null || pgrep -x droidcam-cli >/dev/null; then
    echo 'Önce DroidCam istemcisini ve SanctumFilter kamera akışını kapatın.' >&2
    exit 1
fi
if command -v adb >/dev/null; then
    # Classic istemci ADB sunucusuna açık kamera tanıtıcısını miras bırakabiliyor.
    adb kill-server
fi
for device in /dev/video*; do
    [[ -e "$device" ]] || continue
    name="$(cat "/sys/class/video4linux/${device##*/}/name" 2>/dev/null || true)"
    if [[ "$name" == *Droidcam* || "$name" == *DroidCam* ]]; then
        if fuser "$device" >/dev/null 2>&1; then
            echo "$device hâlâ kullanımda. Aşağıdaki programı kapatıp tekrar deneyin:" >&2
            fuser -v "$device" || true
            exit 1
        fi
    fi
done
sudo -v
if [[ -d "$module_path" ]]; then
    if ! sudo modprobe -r v4l2loopback_dc; then
        echo 'Sanal kamera hâlâ kullanımda; çözünürlük değiştirilmedi.' >&2
        echo 'DroidCam’i tamamen kapatın (sistem tepsisi dahil), SanctumFilter’da Durdur’a basın.' >&2
        echo 'Aşağıdaki aygıt kullanıcılarını kontrol edin:' >&2
        for device in /dev/video*; do
            [[ -e "$device" ]] || continue
            name="$(cat "/sys/class/video4linux/${device##*/}/name" 2>/dev/null || true)"
            if [[ "${name,,}" == *droidcam* ]]; then
                sudo fuser -v "$device" || true
            fi
        done
        exit 1
    fi
fi
sudo modprobe v4l2loopback_dc width=1920 height=1080
printf 'Sanal kamera: %sx%s\n' "$(cat /sys/module/v4l2loopback_dc/parameters/width)" "$(cat /sys/module/v4l2loopback_dc/parameters/height)"
printf 'Şimdi DroidCam’i açıp USB bağlantısını başlatın. Bu ayar bu oturum içindir.\n'
