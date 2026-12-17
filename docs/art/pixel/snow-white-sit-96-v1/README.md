# 스노우화이트 앉기 · 96px 베이스 크기 V1

상태: 사용자 확인(2026-12-18, 디테일 보존 수정 뒤 “괜찮아”). 게임에 연결함(2026-12-18, `apps/client/public/sprites/snow-white/v2/`, `tools/art/sync-snow-white-runtime.py`).

사용자가 “일단 스노우화이트 만들어진거 전부 96px로 맞춰봐”라고 했다. 원래 앉기 `snow-white-sit-v1/`(128px 크기)을 확인받은 96px 정지 `snow-white-idle-96-v1/`과 **똑같은 변환**으로 맞췄다.

- 머리 레이어는 원래 픽셀 그대로, 정지와 같은 정수 이동(앞 (+2,+9), 뒤 (−1,+6)).
- 원래 앉기의 머리 레이어는 67행에서 끊겨 있고 아래로 늘어진 머리카락은 몸 레이어에 있다. 그래서 11배 확대를 보고 정한 상자 안에서 머리카락 색(연보라·흰색, 피부·금색 제외)과 그 바로 옆 바깥 외곽선만 머리로 골랐다(앞 352점, 뒤 534점).
- 그 밖의 몸은 정지와 같은 배율(앞 0.8085, 뒤 0.8636)로 목 기준점을 중심으로 줄였다.
- 경계 정리와 머리 바깥 검은 외곽선 메우기는 정지와 같은 규칙(`snow-white-idle-96-v1/source/clean.py`의 `tidy`).
- 만드는 순서: `snow-white-idle-96-v1/source/motion.py` → `pack_motion.py prepare` → Pixelorama에서 `publish_motion.gd` → `pack_motion.py check`.

## 디테일 보존 수정 (2026-12-18)
사용자가 “먼가 옷의 디테일이 많이 죽어버렸네”라고 했다. 원인은 정리 2번 규칙(외톨이 점)이 1px 대각선 외곽선, 골반 금속판, 붕대, 부츠 반짝임 같은 작은 옷 디테일을 주변 색으로 덮은 것이었다(정지 앞에서만 361점 중 어두운 선 101점). 2번 규칙을 끄고, 줄일 때 외곽선 1.6배·금색 2.5배·흰 반짝임 1.4배로 표를 더 줘 작은 디테일이 남게 했다(`shrink.py`의 `detail_weight`). 머리와 3~5번 규칙은 그대로다. 정지·앉기·걷기를 모두 다시 만들고 .pxo와 검사를 갱신했다.

## 파일
- `sit-se.png`, `sit-ne.png`, 반전 `sit-sw.png`, `sit-nw.png`, `sit-four.png`(위 SE·SW, 아래 NE·NW). 128 캔버스, 96px 몸 자리.
- `snow-white-sit-96-{se,ne}-v1.pxo`: 1컷 3레이어. 96px 앉기 베이스(숨김·잠금)/몸/머리. 베이스는 앞 `garden-body-sit-friends-v1`(16,24), 뒤 `garden-body-sit-ne-v1`(16,24).
- `layers/`: 몸·머리 레이어 PNG.
- `verification.json`: 레이어·반전·알파·색(원래 팔레트 안)·머리 픽셀 보존·원본과 게임 그림 SHA 그대로. 가장 낮은 행은 앞 113, 뒤 110.
