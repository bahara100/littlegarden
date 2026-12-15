# 스노우화이트 256px 정지 V1 확인

2026-11-15. 사용자 요청 범위는256×256px 스화 정지1컷이다. 내장ImageGen 초안을 Pixelorama에서 실제256px/64색으로 정리하고1레이어.pxo를 저장했다. 이전128/160px 자산 및 게임 연결은 변경하지 않았다.

`py tools/art/package-snow-white-idle-256-v1.py`: 실제256px,64색,알파0/255,1연결,유효범위(72,20)..(183,236),편집기PNG동일,3배확대픽셀동일,이전41파일SHA보존 통과. 원본/프롬프트/팔레트/재현GD/편집PNG/ZIP을 보관한다.

`node docs/design/snow-white-idle-256-v1/check-review.mjs`: 데스크톱1440px/모바일330px ×1/2/3배6경우 실제PNG256px/정수배율/가로넘침없음, 투명배경, PNG/.pxo/ZIP/프롬프트 다운로드와 페이지오류없음을 확인했다. `verification.json`과 `desktop.png`/`mobile.png`를 보관한다. 새 작화의 사용자 승인은 별도다.
