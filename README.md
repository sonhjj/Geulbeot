# 글벗

iPhone에서 AI와 대화하고 답변을 편집기로 옮겨 글을 다듬는 SwiftUI 앱입니다. 개발용 서버는 Mac에서 실행합니다.

## Mac에서 실행하기

Xcode와 iPhone 시뮬레이터, Python 3가 필요합니다. 로컬 AI는 llama.cpp의 llama-server와 Qwen2.5-1.5B-Instruct GGUF 모델을 사용합니다. 모델은 별도로 준비합니다.

새 Mac에서는 llama.cpp의 macOS용 실행 파일과 라이브러리를 함께 설치하고, 아래 두 경로를 실제 파일 위치로 바꿔 프로젝트 폴더에서 실행하세요.

```sh
export GEULBEOT_LLAMA_SERVER="/absolute/path/to/llama-server"
export GEULBEOT_MODEL="/absolute/path/to/model.gguf"
./"Start Local AI.command"
```

기존 개발 Mac은 저장된 기본 경로를 사용하므로 실행 파일을 더블클릭하면 됩니다. 터미널 창을 열어 둔 채 Geulbeot.xcodeproj를 열고 iPhone 시뮬레이터에서 실행하세요. 대화 탭에서 질문을 보내고 받은 답변의 ‘편집기로 보내기’를 누르세요.

앱은 localhost:8080으로 접속하고 서버는 127.0.0.1:8081의 모델에 요청을 전달합니다. 이 구성은 같은 Mac의 시뮬레이터용입니다. 데이터 저장 API는 [백엔드 안내](backend/README.md)를 참고하세요.
