# Wonderworks Skills

[English](README.md)

코딩 에이전트에게 3D 웹 작품 만드는 법을 가르치는 스킬 19개입니다. 8개는 모델, 공간, 게임, 소리, 영상처럼 작품 자체를 다루고, 11개는 작품을 담는 웹페이지를 다룹니다. 인터랙티브 3D 갤러리 [Wonderworks](https://github.com/hsu3046/WonderWorks)를 만들며 배운 것과, 그때 필요했던 스크립트를 담았습니다.

공개 규격인 [Agent Skills](https://agentskills.io/specification) 형식을 따릅니다. Claude Code와 Codex가 그대로 읽고, 이 형식을 지원하는 다른 에이전트에서도 쓸 수 있습니다.

| 스킬 | 할 수 있는 일 |
|---|---|
| [wonder-3d-web-studio](skills/wonder-3d-web-studio/SKILL.md) | 3D 웹 작품의 기획, 연출, 검사, 마무리 |
| [wonder-tripo-higgsfield](skills/wonder-tripo-higgsfield/SKILL.md) | Tripo와 힉스필드로 모델, 그림, 소리 만들기. 유료 서비스 없이 하는 방법도 포함 |
| [wonder-blender-models](skills/wonder-blender-models/SKILL.md) | 무거운 원본 모델을 가볍고 움직이는 캐릭터나 물체로 다듬기 |
| [wonder-realtime-portraits](skills/wonder-realtime-portraits/SKILL.md) | 다각도 사진 시안과 렌더를 반복 대조해 실시간 인물과 립싱크 다듬기 |
| [wonder-3d-worlds](skills/wonder-3d-worlds/SKILL.md) | 실내, 거리, 숲, 물, 안개, 빛 같은 공간 만들기 |
| [wonder-threejs-games](skills/wonder-threejs-games/SKILL.md) | 장면을 직접 조작하는 게임으로 만들기 |
| [wonder-music-sfx](skills/wonder-music-sfx/SKILL.md) | 음악과 효과음을 찾고, 만들고, 자르고, 섞기 |
| [wonder-motion-graphics](skills/wonder-motion-graphics/SKILL.md) | 코드로 모션 그래픽 영상 만들기 |

작품을 담는 웹페이지를 다루는 스킬입니다. 이 11개는 본문이 한국어입니다.

| 스킬 | 할 수 있는 일 |
|---|---|
| [web-experience-architecture](skills/web-experience-architecture/SKILL.md) | 여러 장면으로 된 사이트의 순서, 상태, 모바일 동작 설계 |
| [web-scroll-motion](skills/web-scroll-motion/SKILL.md) | 스크롤에 맞춰 바뀌는 화면, 고정되는 장면, 앵커 이동 |
| [web-carousel-gallery](skills/web-carousel-gallery/SKILL.md) | 선택한 항목이 어긋나지 않는 캐러셀과 갤러리 |
| [web-overlay-navigation](skills/web-overlay-navigation/SKILL.md) | 메뉴와 상세 창을 열고, 닫으면 보던 자리로 돌아오기 |
| [web-media-experience](skills/web-media-experience/SKILL.md) | 파비콘과 로딩 화면 만들기, 영상과 음악을 실제 재생 상태와 맞추기 |
| [web-layered-layout](skills/web-layered-layout/SKILL.md) | 겹침, 마스크, 장식이 있으면서 작은 화면에서도 읽히는 배치 |
| [web-3d-interaction](skills/web-3d-interaction/SKILL.md) | 스크롤과 확대를 막지 않고 손가락으로 3D 돌리기 |
| [web-particle-morph](skills/web-particle-morph/SKILL.md) | 입자 무리를 다른 모양으로 바꾸기 |
| [web-glow-postprocessing](skills/web-glow-postprocessing/SKILL.md) | 빛 번짐, 톤매핑, 색 맞추기 |
| [web-realtime-performance](skills/web-realtime-performance/SKILL.md) | 실시간 화면이 느리거나 뜨거워지는 원인 찾기 |
| [web-reference-analysis](skills/web-reference-analysis/SKILL.md) | 참고 사이트나 녹화를 장면과 상태로 나눠 분석하기 |

## 설치

[Node.js](https://nodejs.org) 22.18 이상이 필요합니다. 이 폴더를 옮기지 않을 자리에 받은 뒤, 쓰는 에이전트에 연결합니다.

```bash
git clone https://github.com/hsu3046/wonderworks-skills.git
cd wonderworks-skills
node tools/link.mjs claude codex
```

그다음 새 세션을 여세요. 복사가 아니라 연결이라서 이 폴더에서 `git pull`을 하면 스킬도 함께 바뀝니다. 같은 이름의 폴더가 이미 있으면 건드리지 않고 넘어갑니다. 프로젝트 하나에만 넣기, 복사하기, 연결 풀기는 `node tools/link.mjs --help`에 있습니다.

일부 작업에는 다음 프로그램이 더 필요합니다. 스킬이 시작 전에 알려 줍니다.

| 작업 | 필요한 것 |
|---|---|
| 소리 자르기, 녹화, 그림 자르기 | [ffmpeg](https://ffmpeg.org) |
| 화면 촬영, 속도 측정, 녹화 | Chrome 또는 Chromium |
| 모델, 미리 계산한 빛, 영상의 3D 장면 | [Blender](https://www.blender.org) 5.2 이상 |
| 모션 그래픽 영상 | Python 3.10 이상, numpy, skia-python |
| 모델·그림·소리 생성 | Tripo 또는 힉스필드 계정. 선택 사항이며 크레딧이 듭니다. Codex에서는 유료 ChatGPT 요금제의 Sound 플러그인으로 효과음을 먼저 만듭니다 |

모든 스킬에 유료 서비스 없이 하는 방법도 있습니다.

## 쓰는 법

원하는 것을 말하면 에이전트가 설명을 보고 맞는 스킬을 고릅니다. 한국어로 말해도 됩니다.

> 해 질 녘의 작은 항구를 브라우저에서 걸어 다닐 수 있게 만들어 줘.

> 이 그림 네 장으로 달리는 여우를 만들어 줘. 삼각형은 3만 개 아래로.

> 빗소리가 잡음처럼 들려. 공개해도 되는 더 좋은 소리로 바꿔 줘.

이름으로 직접 부를 수도 있습니다. Claude Code에서는 `/wonder-blender-models`, Codex에서는 `$wonder-blender-models`라고 씁니다.

스킬을 쓰는 에이전트도 크레딧을 쓰거나, 사진을 올리거나, 무언가를 공개하기 전에는 먼저 묻습니다.

## 알아 둘 점

- 숫자는 대부분 우리 작품을 M1 Pro의 Chrome에서 잰 값입니다. 어림한 기준이면 본문에 그렇게 적었습니다.
- 가격, 모델, 약관은 2026년 12월 26일에 확인했습니다. 쓸 때 다시 확인하도록 스킬에 적어 두었습니다.
- 라이선스 설명은 우리가 판단하는 방식이며 법률 자문이 아닙니다.
- 생성한 모델, 그림, 소리 파일은 들어 있지 않습니다.

## 고치기

글과 스크립트의 규칙은 [AUTHORING.md](AUTHORING.md)에 있습니다. 커밋하기 전에 검사합니다.

```bash
node tools/check.mjs
```

## 라이선스

[GNU GPL v3](LICENSE) © 2026 [AIB Inc.](https://www.aib.vote) 스킬로 만든 결과물은 만든 사람의 것입니다. 다만 `assets/`의 파일을 작품에 복사하면 그 파일에는 GPL이 그대로 적용됩니다.
