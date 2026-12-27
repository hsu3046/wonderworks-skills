# 레이어·타이포·배경

## 레이어 계약

stage: 정상 문서 흐름과 최소 높이, isolation:isolate.
content: 의미 있는 제목·본문·미디어·조작.
decor: 장식, pointer-events:none, aria-hidden.
overlay: 탐색/상세, 필요하면 top layer 또는 portal.

장식이 실제 버튼이면 decor에서 분리해 의미 있는 접근 가능한 요소로 만든다. z-index 숫자만 올리기 전에 각 요소의 stacking context와 containing block을 확인한다.

## 예제

MediaFrame.tsx는 자체 제작한 SVG 마스크 ID를 useId로 생성한다. 같은 페이지에 여러 개 배치해도 서로 다른 클립을 사용한다. layered-layout.css를 함께 복사한다. 배경 중복 이미지는 alt 빈 문자열 + aria-hidden으로 두고 전경에 실제 alt를 제공한다.

CSS의 iw-stage, iw-content, iw-sticker, iw-grid, iw-noise 같은 클래스는 선택적으로 사용한다. 색상·간격·기울기·텍스처는 custom property로 바꿀 수 있다. 예제 프레임도 디자인 자산에 맞게 교체할 수 있다.

## 타이포·배경

세로쓰기는 writing-mode와 text-orientation을 조절하고 숫자·문장부호·긴 제목을 확인한다. 글꼴의 실제 line-height와 glyph 폭이 가변 카드 너비에 영향을 준다. 폰트 파일을 패키징하려면 그 출처와 사용 조건을 확인하며, 레퍼런스에서 받은 폰트를 범용 스킬에 포함하지 않는다.

noise 타일은 background-size와 반복 범위를 함께 정한다. 작은 타일을 cover로 확대하거나 repeat를 막으면 입자가 크게 보이거나 작은 패치만 나타날 수 있다. hover에서 rotate/scale을 함께 쓸 때 기존 transform을 덮어쓰지 않도록 내부 wrapper 분리를 검토한다. hover가 없는 터치에서도 조작 의미가 남아야 한다.

## 긴 콘텐츠와 grid/flex 최소 크기

수평 레일이나 긴 텍스트가 grid의 최소 콘텐츠 너비를 키우면 모바일의 1fr 열도 viewport를 넘을 수 있다. 줄어들어야 하는 열은 minmax(0,1fr), 중첩 grid/flex 자식은 min-width:0을 검토한다. overflow가 필요한 실제 레일과 부모 레이아웃의 크기 제한을 구분한다.

## 검증

마스크 여러 인스턴스, 이미지 로딩 실패 대체, 긴 한국어/일본어/영문, 텍스트 확대, 작은 화면을 확인한다. 장식이 링크를 가로막지 않는지 포인터와 키보드로 검사한다. viewport 가로 overflow는 크롭해도 되는 장식인지 콘텐츠 손실인지 구별한 후 처리한다.
