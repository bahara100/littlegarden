# 뒤4번 오른쪽 허벅지 붕대 R11

최초 NE4 수정에서 원래 오른쪽 허벅지 붕대를 다른 다리의 추가 붕대로 잘못 판단해 피부색으로 덮었다. 사용자의 이번 지적을 기준으로 해당 삭제를 정정한다.

`before-pose-fixes-ne-4.png`의 실제 붕대 흰색/명암10픽셀을 정확히 복사했다. 다리 자세·부츠·머리·팔 및 R10의 뒤3번은 유지하며 NW4만 반전한다. 변경은 RGB뿐이고 알파/실루엣은 같다. 원본 R10 전체는 `before-rear-bandage-r11/`에 SHA와 함께 보관했다.

재현: `repair-snow-white-rear-bandage-r11.gd` → NE4 몸 레이어 → 네이티브 .pxo 저장/내보내기 → `package-snow-white-walk-v1.py`. 주 빌더의 잘못된 NE4 삭제 분기도 제거했다. 2레이어4컷 프로젝트/PNG/시트/GIF/ZIP 및 기존 게임 NE시트에 동기화했다.

포장은 원본색10점 일치, 해당 좌표 밖 모든 픽셀·전체알파 동일, 다른 컷 SHA, 기존129개 승인원본/각 백업SHA, 레이어 합성/편집기PNG/48색/연결/반전을 검사한다. 검토 `/snow-white-walk-v1/index.html?v=rear-bandage-r11&dir=ne&frame=4`의 맨 위는 실제 전후 비교다. 작화 승인은 별도다.
