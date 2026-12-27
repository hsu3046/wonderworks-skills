# 텍스트 사이의 캔버스 영역

## 정상 흐름을 기준으로 측정

먼저 CSS grid/flex의 정상 흐름에 제목/설명, 작품 slot, 작품명/CTA를 배치한다. viewport 비율로 각각 절대 배치하면 너비에 비례한 작품과 높이에 비례한 텍스트 간격이 폰마다 달라진다. CSS만으로 충분하면 JS 실측을 추가하지 않는다.

고정/sticky renderer의 작품 위치를 텍스트와 맞춰야 할 때는 양쪽 경계를 같은 좌표계로 측정한다. 섹션/캔버스 local 기준이면 관련 rect의 offset을 빼고, 스크롤 변형된 요소 자체를 위치 기준으로 다시 사용하지 않는다.

    top = copyBottom + gapBefore
    bottom = labelTop - gapAfter
    available = max(0, bottom - top)
    diameter = min(preferredDiameter, available, horizontalLimit)
    centerY = clamp(preferredCenterY, top + diameter/2, bottom - diameter/2)

이는 원형 bounding footprint 예다. 음수 공간에서는 clamp를 계산하기 전에 축소/다음 행/정상 흐름 전환 등 정책을 적용한다. 모든 형상이 원은 아니므로 투영된 가로세로 비율과 허용 회전 범위를 고려한다. 후광·입자 산포 여유도 포함하되 최대 분산 상태 전체를 화면 안에 가둘 필요가 있는지는 연출 의도에 따른다.

## 소유자 연결

배치는 CSS px의 slot rect/여유 영역을 renderer와 입력면에 전달한다. renderer가 이를 카메라/스케일로 변환하며 layout helper가 모핑 좌표나 입자 seed를 바꾸지 않는다. 시각 영역은 커졌는데 hit 영역은 옛 크기인 상태를 피한다.

ResizeObserver·폰트 준비·문구/언어 변경에서 무효화하고 한 프레임 경계에 측정을 합친다. 크기만 바뀌지 않는 부모 위치 이동은 별도 refresh가 필요할 수 있다. 측정값 쓰기가 다시 관측 크기를 바꾸는 feedback loop를 만들지 않는다. backing-store 재할당 여부는 렌더러가 실제 CSS 크기/DPR 변화로 결정한다.

숨겨진 설명은 측정 가능한 layout 상태인지 확인한다. opacity 0과 display none은 다르다. 여러 장면이 같은 무대를 공유하면 현재 설명 기준 또는 최대 설명 높이 기준 중 전환 안정성/공간 효율에 맞게 선택한다.

검증: 짧고 긴 화면, 가로 화면, 폰트 늦은 로딩, 긴 번역, 텍스트 확대, 모션 축소. 공간 부족을 overflow hidden으로 가려 읽을 텍스트나 CTA를 잃지 않는다. 하단 fixed 컨트롤·safe area와 문서 끝 푸터는 별도 장애물로 계산한다.
