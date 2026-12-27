# 회전과 화면 좌표

## 변환 소유권

카메라 orbit과 물체 자체 회전은 다르다. 기존 OrbitControls/ArcballControls 또는 엔진의 입력 체계를 먼저 확인한다. 정면을 유지하는 제품 뷰어에 각도 제한을 없애거나 사용자 요청 없이 전체 입력기를 교체하지 않는다.

오일러 각도 누적 대신 quaternion을 사용하는 자유회전 예:

    distance = hypot(dx, dy)
    axis = normalize(dy, dx, 0)
    delta = quaternion(axis, distance * radiansPerCssPixel)
    target = normalize(delta * target)

0 이동은 생략한다. 이는 정면 축을 기준으로 한 예로 카메라가 회전했으면 view 축을 저장 좌표계로 변환한 뒤 적용한다. 전곱/후곱은 화면 기준/로컬 기준 회전의 차이이므로 무조건 한 순서를 복사하지 않는다. 기본 자세·자동 회전·사용자 회전의 합성 순서를 별도로 정한다. Euler clamp를 제거하는 것만으로 안정된 자유회전이 되지는 않는다.

감도는 CSS px 기준이다. 작품 너비 D만큼 움직일 때 원하는 회전각 θ가 있다면 `θ / max(D, ε)`에서 시작하고 작은 영역의 과도한 감도를 제한한다. 제스처 시작 때 D를 고정하거나 resize 시 제스처를 취소해 중간 배율 점프를 막는다. 각도와 상하 방향 부호는 사용자 테스트로 정한다.

## 추종과 복귀

부드러운 추종의 예는 `alpha = 1-exp(-k*dt)`로 slerp하는 것이다. 놓으면 유지/관성/기준 자세 복귀 중 요구한 정책만 적용한다. 복귀는 release 당시 실제 표시 quaternion을 저장해 시간 기준으로 보간한다. 복귀 중 다시 잡으면 현재 표시 자세에서 target을 시작한다. 오래된 drag target에서 시작하면 튄다.

회전값은 정규화하며 dt·입력을 유한값으로 제한한다. 정지/숨김에서 시계를 멈췄다면 복귀 때 숨겨진 전체 시간을 적분하지 않는다. 회전 q와 -q가 같은 자세라는 점을 고려해 테스트는 성분 일치보다 실제 방향/각도 오차로 비교한다.

## hit 좌표

viewport 기준 clientX/Y에서 캔버스의 CSS rect를 빼고 정규화한다:

    nx = 2*(clientX-left)/width - 1
    ny = 1 - 2*(clientY-top)/height

rect 크기가 0이면 입력을 생략한다. DPR을 이 계산에 다시 곱하지 않는다. 원근 카메라는 ray와 대상 표면/선택한 interaction plane의 교차를 사용한다. 직교 카메라는 같은 정규화 좌표를 카메라 범위로 변환할 수 있다. 단순 rect 정규화는 회전·왜곡된 CSS transform에 충분하지 않으므로 역변환하거나 변형되지 않은 입력면을 둔다.

월드 좌표를 local shader state에 전달한다면 역모델 변환을 적용한다. 화면상 반경은 투영/교차 평면에서 world 크기로 변환한다. shader로 변형한 점을 CPU raycast가 원래 geometry대로 판정하는 문제는 별도로 처리한다. 입력과 렌더링이 같은 현재 포즈/레이아웃을 참조해야 한다.
