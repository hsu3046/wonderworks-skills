# GPU 예산과 비교 실험

## 먼저 기록할 것

CSS 크기, 실제 drawing buffer, 사용 DPR, 포인트/인스턴스 수, simulation·후처리 타깃 크기와 형식, draw 제출 수를 상태별로 기록한다. geometry draw 1회라도 큰 투명 스프라이트/풀스크린 fragment shader는 비쌀 수 있다. indexed draw와 instanced draw도 집계해야 한다.

실제 GPU 타이밍 API가 지원되면 비동기 결과와 disjoint/미지원 상태를 구분한다. API가 없으면 draw 제출/CPU 소요/타깃 픽셀을 대리 지표라고 적는다. 렌더 호출을 감싼 JS 시간은 GPU 실행 시간이 아니다. 동기 readPixels/getParameter/getError 등을 매 프레임 측정에 넣으면 측정 자체가 부하를 바꿀 수 있다.

근거: [MDN WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices). 플랫폼별 지원은 실행 환경에서 확인한다.

## 독립적인 조절 축

- 화면 픽셀 예산: 실제 DPR과 상한, 총 픽셀 예산 P를 사용한다면 `min(deviceDpr, cap, sqrt(P/(cssWidth*cssHeight)))` 형태로 넓은 화면도 제한할 수 있다. 0 크기는 별도 처리하며 P/cap은 제품별 설정이다.
- 후처리: 원본 별/메시 해상도를 보존하고 저주파 blur 타깃만 줄일 수 있다. 단계 수·MSAA·depth/stencil도 실제 사용 여부를 확인한다.
- 계산: 초기값/분포 hash 같은 불변 결과를 캐시할 수 있지만 추가 texture fetch·대역폭·메모리 비용과 교환된다. 먼저 CPU에서 한 번 계산 가능한 데이터인지 검토한다.
- 시뮬레이션: 입력 사이 해석적 상태 평가가 가능한 경우에만 update draw를 생략한다. 충돌·이웃 힘·비선형 물리에는 자동 적용하지 않는다.

품질 단계는 capability와 관측 예산을 근거로 정한다. 기기 이름·hardwareConcurrency·powerPreference만으로 발열/실제 GPU 속도를 단정하지 않는다. 적응 품질은 임계값 주변에서 계속 바뀌지 않게 유지 시간/hysteresis를 두고 사용자의 품질 선택을 존중한다.

## 캐시 정밀도

같은 seed라도 CPU Math.sin과 GPU sin, 또는 다른 GPU의 부동소수 계산 결과가 같다고 보장할 수 없다. 현재 외형 보존이 필요하면 계산 위치/정밀도를 바꾸기 전 같은 기기의 기준 화면을 확보한다. GPU hash 결과를 초기화 때 캐시하는 방법은 기존 GPU 결과 보존에 유용할 수 있으나 RGBA32F가 언제나 이득이라는 의미는 아니다.

정수 ID/임계 등급 선택의 근처는 half-float 양자화로 바뀔 수 있다. 허용오차를 정하고 캐시/비캐시 경로의 배치·등급·최종 픽셀을 비교한다. renderable float capability와 타깃 생성 실패에 폴백을 둔다. 초기 캐시 패스가 바꾼 renderer 상태는 복원한다.

## 비교 실험

1. 동일 seed·시간·포즈·입력·viewport에서 외형 기준을 저장한다. API 키/개인 데이터 없이 로컬 또는 허가된 테스트 환경을 쓴다.
2. 대기/전환/실제 입력/정지/모달/숨김·복귀를 분리해 한 조절 축씩 비교한다. 정지 스크린샷만으로 재생 상태를 검증하지 않는다.
3. 실제 갱신 간격 분포와 긴 프레임, draw/할당/레이아웃/타깃 픽셀, 시각 오차를 따로 기록한다. 평균 FPS 하나로 모두 합치지 않는다.
4. 실기 발열은 같은 밝기·음량·전원 상태·주변 조건·시작 온도에 가깝게 맞춰 동일 시간 시나리오를 비교한다. 실행 순서/냉각 시간도 기록한다. 측정 수단 없이 온도 감소율을 만들지 않는다.

테스트 코드를 운영 프레임에 남기지 않는다. 기존 webapp-testing이 있으면 브라우저 조작 도구로 활용할 수 있으나, 여기의 상태/비용 검증 기준을 대체하지는 않는다. 지속 렌더·음악 앱은 networkidle이 오지 않을 수 있어 앱 준비 신호/요소/첫 정상 프레임을 기다린다.
