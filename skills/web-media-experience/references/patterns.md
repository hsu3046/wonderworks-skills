# 미디어 상태와 장면

## React 재생 hook

useMediaPlayback(ref, sourceKey)를 실제 audio/video ref에 연결한다. sourceKey가 달라지면 이전 요청을 무효화하고 상태를 초기화한다. play는 사용자 버튼에서 호출하고, 반환되는 status로 버튼과 시각 효과를 표시한다. hook은 원격 오디오를 다운로드하거나 autoplay를 강제하지 않는다.

status: idle / starting / playing / paused / ended / blocked / error. message는 재생 실패 이유를 사용자에게 보여줄 수 있는 기본 메시지이며 서비스 언어로 수정한다. waiting을 별도 buffering 상태로 표시해야 하는 플레이어는 이벤트를 확장한다.

## 인트로 상태표

| 입력 | 전환 |
| --- | --- |
| 최소 연출 시간 완료 + 핵심 미디어 준비 | 나가기 전환→본문 |
| 준비 실패 또는 최대 대기 초과 | poster/정적 본문으로 진행 |
| 건너뛰기 | 남은 대기 취소→본문 |
| 화면 이탈/unmount | 이벤트·타이머 정리 |

최소 시간은 선택 사항이며 실제 로딩 여부를 표시하는 지표와 구별한다. 실패해도 핵심 콘텐츠를 사용할 수 있게 한다. 애니메이션 속성에 !important를 부여하면 keyframes의 값이 이기지 못할 수 있으므로 실제 computed style과 종료 상태를 확인한다.

## 반응형 영상·사진

가능하면 한 video 요소의 source/크롭을 조정하고, 별도 PC·모바일 소스가 꼭 필요하면 비활성 소스가 불필요하게 재생/다운로드되지 않게 한다. portrait/landscape 파일 선택, poster의 비율, muted와 playsInline을 확인한다.

사진 갤러리가 독립 스크롤인지 자동 slideshow인지 구별한다. SCROLL 표시의 반복 애니메이션을 사진 자동 전환의 증거로 취급하지 않는다. 오디오가 playing일 때 회전을 실행하고 paused일 때 animation-play-state를 paused로 유지하면 회전 각도를 보존할 수 있다.

## 검증

실제 media playing/pause 이벤트, play Promise 거절, 재생 직후 정지, source 변경과 unmount, media error를 확인한다. 테스트에서 재생 성공을 강제로 반환한 경우 실제 디코딩/출력 검증이라고 보고하지 않는다. 실제 오디오 청취·모바일 자동재생 정책은 별도 환경 확인이다.

API 근거: [HTMLMediaElement.play()](https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/play). Promise 성공 전 UI가 재생 성공을 가정하지 않게 한다.
