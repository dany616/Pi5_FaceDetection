#!/bin/bash
# config.txt에 cam1 오버레이를 추가해 cam0, cam1 두 포트를 모두 점검할 수 있게 한다.
# 사용법: sudo bash add_cam1.sh
set -e
CONFIG=/boot/firmware/config.txt

# 1) 백업 (기존 config.txt.bak은 덮어쓰지 않도록 날짜를 붙인다)
cp "$CONFIG" "$CONFIG.bak-$(date +%Y%m%d)"

# 2) cam1 줄이 없을 때만 cam0 줄 바로 다음에 추가
if grep -q '^dtoverlay=ov9281,cam1' "$CONFIG"; then
    echo "이미 cam1 오버레이가 있음"
else
    sed -i '/^dtoverlay=ov9281,cam0,arducam$/a dtoverlay=ov9281,cam1,arducam' "$CONFIG"
fi
sync

echo "=== 현재 카메라 설정 ==="
grep -nE 'camera_auto_detect|ov9281' "$CONFIG"
echo "cam0, cam1 두 줄이 보이면 성공. 'sudo reboot'로 재부팅하세요."
