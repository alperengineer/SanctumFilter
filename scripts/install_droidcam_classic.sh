#!/usr/bin/env bash
# Bu bilgisayarda hazırlanmış ve doğrulanmış Classic DroidCam kurulumunu tamamlar.
# Yönetici parolasını yalnız sudo'nun terminal istemine girin.
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
archive="$project_dir/.tools/droidcam-classic/client.zip"
client_dir="$project_dir/.tools/droidcam-classic/client"
kernel_version="$(uname -r)"

if [[ ! -f "$archive" || ! -d "$client_dir/v4l2loopback" ]]; then
    echo 'Hazırlanmış DroidCam dosyaları bulunamadı. Bu betik bu çalışma klasörü için hazırlanmıştır.' >&2
    exit 1
fi
printf '%s  %s\n' '28b1af50f7a9cdb7e6035b3c2e85dbd8428dbc1ad881dbeb89cab3a6237fb66c' "$archive" | sha256sum --check --status

# Kurulacak istemciler doğrulanmış arşivdeki dosyalarla birebir aynı olmalı.
for name in droidcam droidcam-cli droidcam.desktop icon2.png; do
    cmp -- "$client_dir/$name" <(unzip -p "$archive" "$name")
done

for destination in /usr/local/bin/droidcam /usr/local/bin/droidcam-cli; do
    if [[ -e "$destination" ]]; then
        echo "Zaten kurulu: $destination. Mevcut kurulumu korumak için duruldu." >&2
        exit 1
    fi
done

# Yeni çekirdeğe geçilmişse o çekirdeğin kernel-devel paketi gereklidir.
make -C "$client_dir/v4l2loopback"
module="$client_dir/v4l2loopback/v4l2loopback-dc.ko"
if [[ "$(modinfo -F vermagic "$module")" != "$kernel_version "* ]]; then
    echo 'Derlenen sürücü çalışan çekirdekle eşleşmiyor.' >&2
    exit 1
fi
if mokutil --sb-state 2>/dev/null | grep -q 'SecureBoot enabled'; then
    echo 'Secure Boot açık; modülün imzalanması gerekir. İmzasız sürücü kurulmadı.' >&2
    exit 1
fi

echo 'İstemci, masaüstü girdisi ve sanal kamera sürücüsü kurulacak. Ses sürücüsü kurulmaz.'
sudo -v
sudo dnf install libappindicator-gtk3
sudo install -m 0755 "$client_dir/droidcam" /usr/local/bin/droidcam
sudo install -m 0755 "$client_dir/droidcam-cli" /usr/local/bin/droidcam-cli
sudo install -m 0644 "$client_dir/icon2.png" /opt/droidcam-icon.png
sudo install -m 0644 "$client_dir/droidcam.desktop" /usr/share/applications/droidcam.desktop
sudo install -D -m 0644 "$module" "/lib/modules/$kernel_version/extra/v4l2loopback-dc.ko"
sudo depmod -a "$kernel_version"
sudo modprobe v4l2loopback_dc width=640 height=480
printf '\nKurulum tamamlandı. İstemciyi normal kullanıcı olarak açın: droidcam\n'
printf 'Yeniden başlatma sonrası gerekirse: sudo modprobe v4l2loopback_dc\n'
printf 'Çekirdek güncellenirse sürücünün yeni çekirdek için yeniden derlenmesi gerekir.\n'
