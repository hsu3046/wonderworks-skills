# 스크롤 구현 패턴

## 진입과 진행률

IntersectionObserver는 진입 감지에 사용한다. 임계값을 여러 개 둔 관찰 결과를 모든 프레임의 진행률로 취급하지 않는다. 연속 진행률은 측정 지점에서 계산한다.

p = clamp((rootTop + viewportHeight × start - markerTop) / (markerHeight + viewportHeight × (start - end)), 0, 1)

예제 helper는 이 범위를 사용한다. 내부 스크롤 root는 border를 제외한 client 영역을 기준으로 한다. transform/scale 되는 콘텐츠 대신 정상 흐름 wrapper를 marker로 전달한다. 부모 레이아웃이 이동하지만 marker 크기는 같을 때 helper.refresh()를 호출한다.

## sticky 장면

wrapper가 문서에서 충분한 높이를 가지고, 그 안의 시각 영역만 sticky가 되게 한다. 상위 overflow, 실제 scroll container, sticky top, 다음 섹션의 겹침 순서를 확인한다. 앵커는 wrapper 또는 앞쪽 0높이 marker에 둔다. 화면 맨 아래에서 sticky 요소 자체에 scrollIntoView를 호출하면 문서의 시작 위치로 돌아오지 않을 수 있다.

## 문장 강조

React 렌더링에서 문자/단어를 분할하고 시각 span은 aria-hidden으로 처리하거나, 보조기술이 온전한 문장을 한 번 읽게 구성한다. 조합 문자·이모지에는 Intl.Segmenter 지원 범위를 확인하거나 단어 단위를 선택한다. 한국어를 영문 공백 기준으로만 처리하지 않는다. 원문 문자열과 접근 가능한 이름을 보존한다.

## 검증

시작 직전/중간/완료, 역방향 이동, 내부 root 스크롤, lazy 이미지와 font 로딩, resize를 확인한다. 모션 축소를 실행 중 변경했을 때 내용을 숨기지 않는지, unmount 이후 callback이 계속 호출되지 않는지 확인한다. 예제의 observer 임계값과 start/end는 디자인 파라미터이며 원본 사이트 수치가 아니다.

API 근거: [Intersection Observer](https://developer.mozilla.org/en-US/docs/Web/API/Intersection_Observer_API), [ResizeObserver](https://developer.mozilla.org/en-US/docs/Web/API/ResizeObserver). 브라우저 지원과 라이브러리 API를 새로 결정할 때는 현재 프로젝트의 대상 환경을 확인한다.
