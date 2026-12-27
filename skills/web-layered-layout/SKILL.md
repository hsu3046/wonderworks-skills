---
name: web-layered-layout
description: 콘텐츠·장식의 겹침, 비정형 카드, SVG 마스킹, 노이즈·그리드와 타이포 중심의 반응형 웹 레이아웃을 구현한다. 콜라주·편집 디자인·프레임형 미디어처럼 레이어 관계가 중요한 요청에 사용한다.
license: GPL-3.0-only
---
# 레이어와 비정형 레이아웃

콘텐츠 흐름을 유지하면서 장식·마스크·기울기·그림자로 공간을 구성한다. 특정 레트로 스타일, 색상, 폰트나 참고한 사이트의 좌표를 기본값으로 강제하지 않는다.

## 구성 순서

콘텐츠의 읽는 순서와 정상 흐름 크기를 먼저 잡고, 장식의 위치 기준을 섹션/카드/viewport 중 선택한다. 시각적 겹침과 클릭·포커스 순서는 따로 확인한다.

섹션은 필요한 범위에서 isolation으로 묶고, 장식은 pointer-events:none으로 콘텐츠 조작을 가로막지 않게 한다. transform/filter/opacity가 만든 stacking context를 확인한다. 사이트 전체 z-index를 계속 높이는 수정은 피한다.

마스크 안의 이미지 비율과 크롭을 정하고, SVG ID는 인스턴스마다 유일하게 만든다. 전경 contain + 배경 blur가 필요한 경우 중복 배경은 장식으로 처리한다. 긴 텍스트·폰트 로딩·세로쓰기가 카드 크기에 미치는 영향을 확인한다.

작은 화면에서는 원래 좌표를 일괄 축소하지 말고 읽는 순서와 여백에 맞춰 재배치한다. 축소/숨길 장식과 유지할 콘텐츠를 명시한다. overflow 숨김으로 콘텐츠나 focus ring 손실을 덮지 않는다.

## 자료

- [MediaFrame.tsx](assets/MediaFrame.tsx), [layered-layout.css](assets/layered-layout.css): 자체 제작한 프레임과 CSS 장식 예제. React useId로 마스크 ID 충돌을 막는다.
- [patterns.md](references/patterns.md): 레이어 계약, 타이포·배경 패턴, hover/터치와 검증.
- 텍스트와 캔버스 작품이 작은 화면에서 겹치면 [canvas-slot.md](references/canvas-slot.md): 실측 가용 영역과 카메라/입력면의 연결. 3D 셰이더 자체는 다루지 않는다.

장식을 끈 상태에서도 콘텐츠 흐름이 성립하는지, 겹친 요소의 클릭 영역, 200% 텍스트 확대, 작은 화면과 긴 문구를 확인한다. 동작 타이밍/스크롤 연동은 해당 기능의 상태 소유자와 조율한다.
