# 글벗 데이터 서버

프로젝트 루트에서 `python3 backend/server.py serve`로 실행한다. Mac의 127.0.0.1:8080에서 요청을 받고 대화와 초안을 backend/data/workspaces.sqlite3에 저장한다. 서버를 다시 시작해도 데이터는 유지된다.

사용자 한 명당 `python3 backend/server.py create-user`를 한 번 실행한다. 출력된 비밀 토큰은 해당 사용자의 데이터 전체를 읽고 쓸 수 있으므로 개인적으로 보관한다. 서버에는 토큰의 해시만 저장한다.

## 앱 연결 규격

모든 요청에 `Authorization: Bearer <사용자 토큰>` 헤더를 보낸다.

- GET /v1/workspace 는 현재 revision과 workspace를 반환한다. 처음에는 revision이 0이고 초안과 대화 목록은 비어 있다.
- PUT /v1/workspace 는 아래 형식으로 전체 작업 공간을 저장하고 새 revision을 반환한다. conversations에는 Swift Conversation과 같은 id, exchanges 배열을 넣는다. 각 exchange에는 id, prompt, reply가 있다. id는 UUID 문자열이다.
- 409가 돌아오면 다른 저장이 먼저 완료된 것이다. 서버 내용을 다시 읽고 사용자의 편집 내용을 보존한 뒤 충돌을 해결한다. 요청 크기 한도는 4 MiB다.

```json
{"revision":0,"workspace":{"draft":"첫 초안","conversations":[]}}
```

이 서버는 Mac 내부에서 사용하는 저장 서비스다. 실기기에서 팀과 공유하려면 인증 토큰을 보호하는 HTTPS 접속 경로가 필요하다. Swift 앱의 로컬 기록을 처음 연결할 때는 서버와 기기 양쪽 내용을 확인한 뒤 이전한다.
