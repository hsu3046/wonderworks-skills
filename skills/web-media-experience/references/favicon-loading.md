# 파비콘과 로딩 화면

## 1. 이미지를 어디에 쓸지 구별한다

탭에서는 한눈에 구별할 수 있는 윤곽이 중요하다. 목록에서는 작품의 특징이 작은 카드 안에 들어와야 한다. 전체 화면에서는 서로 다른 화면 비율에 맞춰 잘라 내도 피사체와 안내 문구가 함께 보여야 한다. 각 용도에 파일이나 설정을 따로 배정한다. 배경만 바꿨을 때 공유 이미지, 동영상 포스터, 본문 로고가 바뀌지 않게 한다.

## 2. 작은 크기부터 그린다

기존 로딩 심벌이 있다면 외곽선과 특징 한 가지를 남긴다. 탭과 본문 로고가 파일을 공유하고 있으면 탭 파일을 분리한다. 다음은 물방울 예시다. 작품에 맞는 경로와 색으로 바꾼다.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
     fill="none" stroke="currentColor" stroke-width="2.1"
     stroke-linecap="round" stroke-linejoin="round">
  <style>
    :root { color: #16654f }
    @media (prefers-color-scheme: dark) { :root { color: #84e0b5 } }
  </style>
  <path d="M12 2C10 6 4.5 10 4.5 14.5A7.5 7.5 0 1 0 19.5 14.5C19.5 10 14 6 12 2ZM9 14Q9 17 12 18"/>
</svg>
```

- 투명한 바탕에 한 색으로 시작한다. 예시의 24단위 좌표와 약 2단위 선 두께는 Wonderworks에서 쓴 값이다. 16px에서 안쪽 구멍이 막히면 선이나 장식을 줄인다.
- SVG 안에서 밝은 모드와 어두운 모드를 지정한다. HTML의 스타일은 탭에서 별도로 읽은 SVG에 전달되지 않는다.
- `<link rel="icon" type="image/svg+xml" href="./favicon.svg">`를 해당 페이지의 head에 연결한다. 기존 프레임워크가 아이콘을 자동 생성한다면 그 설정부터 확인한다. 중첩 경로와 단일 파일 내보내기에서도 경로와 내장 여부를 확인한다.

## 3. 화면을 채울 장면을 고른다

사용 허가가 있는 원본 영상의 여러 시점, 고해상도 정지 이미지, 실제 작품에서 조작부를 숨긴 캡처를 비교한다. 컷 경계와 자막, 검은 프레임을 피한다. 인물이나 동물은 눈, 제품은 사용자가 알아볼 부분이 세로 화면에 남는지 본다. 원본 파일과 영상 시점 또는 캡처 조건을 기록한다.

```sh
ffmpeg -n -ss 10.7 -i preview.mp4 -frames:v 1 -c:v libwebp -quality 80 arrival.webp
```

시간은 예시다. 품질 80은 Wonderworks의 인코딩 시작값이다. 결과의 크기와 화질을 보고 선택한다. 실제 경로에서 사용할 배경 하나만 미리 불러온다. 이미지가 늦거나 실패해도 제목이 읽히도록 바탕색을 둔다.

## 4. 초점과 글자 대비를 따로 조절한다

아래는 Wonderworks의 구도를 일반 페이지에 맞춘 예시다. `.arrival` 안에 `.caption`을 두고 제목, 상태, 진행률을 그 안에 넣는다. 화면 크기에 따른 블러 수치와 색은 실제 장면을 보며 조정한다.

```css
.arrival {
  position: fixed; inset: 0; isolation: isolate; overflow: hidden;
  display: grid; align-items: end; padding: 10vh 6vw;
  background: #141619; color: white;
}
.arrival::before {
  content: ""; position: absolute; z-index: -2; pointer-events: none;
  inset: -12px -12px calc(var(--lift, 0vh) - 12px);
  background: url("./arrival.webp") var(--focus, 50% 50%) / cover no-repeat;
  filter: blur(clamp(1.4px, .21vmax, 4px)) brightness(var(--light, 1));
  mask-image: linear-gradient(black 70%, transparent);
}
.arrival .caption { position: relative; min-width: 0; overflow-wrap: anywhere }
.arrival .caption::before {
  content: ""; position: absolute; z-index: -1; pointer-events: none;
  inset: -30vh -100vw -20vh;
  background: linear-gradient(transparent, #090d1640 14vh, #090d16cf 30vh, #080a10f5);
}
```

- 세로 화면에서 오른쪽 피사체가 잘리면 `--focus: 65% 50%`처럼 첫 값을 올린다. 바닥에 있는 주인공이 제목 뒤에 숨으면 `--lift: 12vh`부터 시험한다. 값은 예시다.
- `--light`는 1이 원래 밝기다. 글자가 묻히면 제목에 붙은 그라데이션을 먼저 조정한다. 긴 제목이 두 줄이 되거나 재시도 버튼이 나타나도 배경이 따라온다.
- 가로로 짧은 화면에서 문구가 잘리면 패딩을 줄이고 세로 스크롤을 허용한다. 렌더링 비용이 크면 미리 흐리게 저장한 배경과 비교하고 블러를 중복 적용하지 않는다.

## 5. 실제 진입에서 확인한다

- 밝고 어두운 브라우저 탭에서 아이콘을 확인한다. 이전 아이콘이 보이면 최종 HTML의 링크와 응답을 먼저 확인한 뒤 새 프로필에서 캐시 영향을 분리한다.
- 넓은 화면과 세로 휴대폰에서 피사체 위치, 긴 제목, 진행률, 뒤로 가기와 재시도를 확인한다. 느린 연결, 이미지 누락, 실제 장면 실패, 모션 축소도 시험한다.
- 진행률은 측정 가능한 값이 있을 때만 표시한다. 첫 프레임이 준비되면 가림막과 입력 차단을 함께 해제한다. 소리 재생 권한과 장면 준비 상태를 분리한다.
