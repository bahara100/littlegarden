# 홍련 낚시 V2 · 실제 맵 적용

2026-10-24 사용자가 두 배 칼집의 호숫가 미리보기를 보고 “응 좋아. 반영해.”라고 승인했다. V2 자세와 두 배 길이의 칼집, 끝에 감은 줄/매듭을 실제 맵의 기본 낚시에 적용했다. 기존 제작 기록의 V1 유지/검수 전/게임 미연결 결정은 이번 승인으로 대체한다.

`SCARLET_FISHING`은 승인된 V2 프로필을 사용한다. Canvas와 Phaser 모두 같은 128px 네이티브 PNG와 SE(114,71)/NE(119,72) 끝 좌표를 사용하며 SW/NW는 전신 반전한다. Phaser에 캐릭터 바로 위 깊이의 줄감기 레이어를 추가했다. 물 위 줄과 찌는 기존 장면 깊이를 따르고, 낚시 종료/꾸미기에서는 줄과 줄감기를 지운다. 정지/걷기/앉기 원화, 다른 친구와 저장배치는 바꾸지 않았다.

검증:

- `npm run check`: 통과.
- `npx tsx --test tests/life/scarlet-fishing.test.ts`: 4개 통과. 실제 게임 기본 V2/원본 PNG 일치, 네 방향 끝과 매듭 연결, 마른땅 접근/종료 확인.
- `npx playwright test tests/e2e/scarlet-fishing.spec.ts`: 배포 빌드와 2개 검사 통과. 두 렌더러의 V2 PNG 응답, 실제 낚시하기 버튼과 자유롭게 놀기, 다른 친구 UI 확인.
- `node docs/design/scarlet-fishing-v2-runtime/check-fishing.mjs`: 양 렌더러 ×4방향 실제 맵 그림 및 접근/종료 확인. Phaser 표시 텍스처의 픽셀은 승인 V2 원본과 동일하며 줄감기는 캐릭터 위에 그려진다. 종료 후 두 줄 레이어가 비고 정지 자세로 복귀한다. 각 렌더러에서 회전/이전 크기 호수의 160개 찌 위치가 실제 파란 물 픽셀에 놓이는 것도 확인했다.
- `py tools/art/package-scarlet2-fishing-v2.py`: 376개 이전 원본, 짧은 버전 백업, 네이티브 합성/팔/머리/부츠, 52열 칼집과 금색 끝 보존 검사 통과. 승인/맵 연결 상태를 편집 ZIP과 메타데이터에도 반영했다.

`verification.json`과 `phaser-*.png`/`canvas-*.png`에 실제 맵 검사 결과를 보관한다. 원본 V1 및 짧은 V2 백업은 보존했다.
