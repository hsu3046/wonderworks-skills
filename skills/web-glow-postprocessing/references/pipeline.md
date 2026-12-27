# 광원·색 공간·합성

## 파이프라인 계약

입력 색/텍스처, 작업 타깃, 화면 출력의 색 공간을 구분한다. 색 이미지와 위치·속도·노멀 같은 비색상 데이터는 같은 변환을 받지 않는다. 선형 HDR에서 Bloom을 계산하는 구성이 필요하다면 1보다 큰 밝기가 중간 버퍼에서 잘리지 않게 형식을 선택한다. 톤매핑을 먼저 해 밝은 영역이 압축되면 threshold 의미도 바뀐다.

엔진/composer가 수행하는 tone mapping과 화면 인코딩을 확인해 최종 경로에 각각 한 번만 적용한다. Three.js addons composer와 pmndrs postprocessing은 출력 처리 방식이 같다고 가정하지 않는다. 한쪽의 OutputPass를 다른 쪽에 무조건 추가하지 않는다. 사용자 지정 ShaderMaterial/RawShaderMaterial도 실제 컴파일 경로의 출력 변환을 확인한다.

근거: [Three.js 색 관리](https://threejs.org/manual/pages/color-management.html). 정확한 API·자동 변환은 프로젝트에 설치된 버전과 셰이더/패스 구현을 확인한다.

## 광원과 번짐은 별개

메시의 emissive, 점 스프라이트의 밝은 core 등 원본 광원을 먼저 만든다. 핵심 형태의 선명도 문제를 Bloom 강도 증가로 덮지 않는다. 입자라면 core/halo/선택적 ray를 분리하고, 크기·밝기 계층은 고정 seed로 유지할 수 있다. 모든 점을 크게/밝게 하면 총 개수가 적어도 빽빽하고 뿌옇게 보인다.

additive blending은 별 같은 빛 표현에 유용하지만 일반 불투명/반투명 물체 전체에 적용할 규칙이 아니다. alpha/premultiplied-alpha와 clear alpha가 배경 DOM에 어떻게 합성되는지도 확인한다. depth를 끄는 선택은 가림이 불필요한 효과에서만 한다.

## 상태 의존 배경 오류 진단

선행 simulation/clear가 켜져 있을 때만 정상이라면 이전 패스의 공유 renderer 상태에 의존하는지 확인한다. 현재 render target, viewport/scissor, clear color/alpha, 출력 색 공간을 패스 경계에서 살핀다. 별도 패스는 자신이 바꾼 상태를 복원하거나 다음 소유자가 명시적으로 설정하게 한다.

확인된 한 사례(Three.js 0.180.0 + postprocessing 6.38.3): 불투명 scene의 배경을 별도 ClearPass로 지울 때 직전 화면 출력의 sRGB clear 값이 linear 타깃에 재사용됐다. scene.background가 타깃에 맞춰 지우도록 하고 RenderPass의 선행 clear를 끄는 수정으로 해결했다. 이는 그 파이프라인의 사례이지 모든 ClearPass를 끄라는 규칙이 아니다. 투명 합성/잔상/부분 viewport는 다른 clear 계약이 필요하다.

## 해상도와 폴백

원본 장면, Bloom 추출/blur, 최종 합성의 실제 타깃 크기를 각각 기록한다. CSS 크기와 DPR이 이중 적용되지 않게 한다. composer resize가 effect 크기를 다시 설정할 수 있으므로 호출 순서와 최종 타깃을 검증한다.

postprocessing 6.38.3의 mipmap Bloom 사례에서는 resolutionScale만 바꿔 기대한 경로가 줄지 않아 composer resize 뒤 Bloom setSize를 적용했다. 다른 버전·효과 모드에 이 처방을 맹목적으로 복사하지 않는다. 설정값 대신 실제 렌더 타깃/설치 소스를 확인한다.

half-float 렌더 가능, 필터링, 혼합 등 필요한 capability를 구분하고 타깃 생성 실패도 처리한다. 후처리를 생략한 경로도 배경/색/읽을 콘텐츠를 유지해야 한다. 사용하지 않는 depth·stencil·MSAA는 필요 없음을 확인한 경우에만 제거한다.

타깃 두 축을 r배로 줄이면 해당 타깃 픽셀은 r²배다. 이것이 전체 GPU 시간이나 발열의 r²배 감소를 의미하지 않는다. 동일 포즈 비교의 작은 픽셀 차이를 인정하고 목표 시각 품질 허용범위를 정한다.
