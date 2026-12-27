---
name: web-3d-interaction
description: 웹의 3D 뷰어·캔버스에서 드래그 회전, 포인터 좌표 변환, 탭 입력과 모바일 스크롤·핀치 중재를 구현한다. 제품·조형물 조작이나 터치 간섭 수정에 사용하며 일반 DOM 드래그앤드롭·캐러셀·입자 물리 계산은 다루지 않는다.
license: GPL-3.0-only
---
# 3D 조작과 네이티브 제스처

입력의 소유권과 3D 변환을 연결한다. 기존 camera/object controls가 요구를 만족하면 유지한다. 자유회전, 극각 제한, 관성 유지, 놓으면 복귀 중 어떤 정책인지 먼저 구별하며 특정 조작 방식을 강제하지 않는다.

## 입력 계약

- 조작 대상이 camera인지 object인지, 영향 영역이 캔버스 전체인지 실제 작품 영역인지 정한다. 텍스트·링크·화면 가장자리와 겹치는 투명 입력면을 만들지 않는다.
- CSS 좌표, 정규화 화면 좌표, world/object 좌표를 구별한다. 반응 지점을 renderer에 넘길 때 좌표계·반경 단위·입력 시각을 명시한다. 힘의 적분/입자 버퍼 갱신은 렌더러가 담당한다.
- mouse/pen/touch는 실제 이벤트의 pointerType으로 구분한다. coarse pointer 기기라도 연결된 마우스를 배제하지 않는다.

## 필요한 자료

- 360도 조작·감도·중간 복귀 및 hit 좌표: [rotation-mapping.md](references/rotation-mapping.md).
- 스크롤 가능한 페이지의 터치·탭·핀치 충돌: [touch-ownership.md](references/touch-ownership.md).

조작 시작/종료/cancel은 회전뿐 아니라 진행 중인 장면 이동에도 전달한다. 이동 소유자에게 취소 신호를 보내되 이 스킬이 scrollTo·스냅 복원을 동시에 관리하지 않는다. pointer capture는 브라우저의 네이티브 제스처 소유권을 빼앗는 API가 아니다.

## 검증

회전 중 축 변경·한 바퀴 이상·release 도중 regrab, resize와 줌 이후 좌표를 확인한다. 터치는 세로 스크롤·얕은 대각선·탭·두 번째 손가락·핀치·cancel·캡처 이관을 실제 접촉 입력으로 확인한다. 일시정지·모달·화면 이탈·unmount 뒤 활성 조작이 남지 않아야 한다.

키보드/리셋 등 필요한 대체 조작과 모션 축소에서의 동작을 제품에 맞게 남긴다. 브라우저 자동화의 터치 에뮬레이션과 실기 Safari의 주소창·가장자리 제스처·조작감 검증은 구분한다.

© 2026 AIB Inc. (https://www.aib.vote)
