# Thanh's agent

Agent riêng của Thanh, chạy bằng Claude Code. Bạn chat trong terminal (hoặc app desktop) và ra lệnh
như một bot: kiểm tra PR, merge, sửa CI, deploy và theo dõi dịch vụ trên Railway.

Không có server hay web riêng. "Bộ não" là Claude Code (dùng gói Pro của bạn), còn quy tắc, lệnh
và các lớp an toàn nằm trong repo này nên có lịch sử git và sửa được bất cứ lúc nào.

## Cài đặt (làm một lần)

1. Cài [Claude Code](https://code.claude.com/docs/en/quickstart), [GitHub CLI](https://cli.github.com/)
   (`gh auth login`) và [Railway CLI](https://docs.railway.com/guides/cli) (`railway login`), cùng Python 3.
   Trên Windows, đổi `python3` thành `python` (hoặc `py`) trong `.claude/settings.json`.
2. Clone repo này, rồi mở `agent.config.json` và điền:
   - `github` của từng repo (đang để `THAY_BANG_...`),
   - lệnh `install/lint/test/build` đúng với repo,
   - `railway.service` và `health_url` nếu có.
3. Làm một mình thì giữ `"require_approval": false` (GitHub không cho tự approve PR của chính bạn).
   Làm nhóm thì đổi thành `true`.
4. Chạy thử các bài kiểm thử: `python3 -m unittest discover -s tests` (23 bài, phải xanh hết).
5. Mở Claude Code **trong thư mục này** (`claude`). Khi được hỏi có tin tưởng thư mục không, đọc
   `.claude/settings.json` rồi mới đồng ý. Gõ `/hooks` để xác nhận hook `guard.py` đã nạp.

## Các lệnh

| Lệnh | Việc | Có ghi/thay đổi gì không |
|---|---|---|
| `/pr 42` | Review PR, chạy cổng merge | Không |
| `/merge 42` | Cổng merge, xin xác nhận, squash merge | Có, sau khi bạn gõ ok |
| `/ci 42` | Tìm nguyên nhân CI đỏ | Không (chỉ sửa khi bạn đồng ý) |
| `/deploy <service> status\|redeploy\|up` | Kiểm tra, xin xác nhận, deploy Railway | `redeploy`/`up` có, sau khi bạn gõ ok |
| `/health all` | Trạng thái, log, URL sức khỏe | Không |
| `/standup` | Nháp standup 24 giờ qua | Không |
| `/deps` | Thư viện lỗi thời, lỗ hổng | Không |
| `/rule <bài học>` | Ghi quy tắc mới vào `docs/LESSONS.md` | Có, sau khi bạn duyệt |

Có nhiều repo trong config thì gõ kèm tên: `/pr Thanh1623/ten-repo 42`.

## Mô hình an toàn: 4 lớp

1. **Quyền trong `.claude/settings.json`**: đọc thì tự do, `gh pr merge`, `git push`, `railway up/redeploy`
   luôn hỏi bạn, còn force push, `railway variables`, `gh api` và đọc `.env` bị cấm.
2. **Cổng merge `scripts/merge_gate.py`**: kiểm tra bằng code (không phải bằng lời) PR phải mở, không
   draft, không conflict, CI xanh, đủ approve, không có label `hold`/`wip`, không chạm file nhạy cảm
   (migration, `.env`, Dockerfile, workflow...). Merge dùng `--match-head-commit` nên chỉ merge đúng bản đã kiểm tra.
3. **Hook `scripts/guard.py`**: chặn các cách đi vòng qua luật như `bash -c "..."`, `/usr/bin/gh`,
   `git -C`, đưa dữ liệu vào shell qua pipe.
4. **Branch protection trên GitHub**: lớp cuối, hãy bật cho nhánh `main` (bắt buộc CI, cấm force push).
   Đây là lớp duy nhất không phụ thuộc vào máy bạn hay vào Claude.

Đọc thêm: luật Bash chỉ khớp dạng lệnh viết thông thường, không phải ranh giới bảo mật tuyệt đối.
Đó là lý do có lớp 2, 3 và 4. Dùng token GitHub quyền tối thiểu cho `gh` nếu có thể.

## Dạy agent: mỗi lần sai, thêm một quy tắc

Agent không tự học giữa các phiên. Cách nó "khôn dần" là quy tắc trong file:

1. Agent làm sai, bạn nói đúng phải thế nào.
2. Gõ `/rule <bài học>`. Agent viết thành một dòng ngắn, kiểm tra trùng/mâu thuẫn, bạn duyệt rồi nó ghi vào
   `docs/LESSONS.md`. Commit file đó để có lịch sử.
3. Vài tuần một lần, dọn các dòng lỗi thời. `/rule` từ chối mọi quy tắc làm yếu cổng an toàn.

## Chạy tự động mỗi ngày

Xem `docs/SCHEDULED_TASKS.md`: hai tác vụ chạy trên cloud (tóm tắt GitHub buổi sáng, nháp standup), chỉ đọc.
Deploy và kiểm tra Railway giữ chạy trên máy bạn vì cloud không có Railway CLI.

## Những điều chưa được kiểm chứng (hãy tự thử trước khi tin)

- Chưa chạy thử với repo và Railway thật của bạn. Phần được kiểm thử tự động là `merge_gate.py` và `guard.py`
  (23 bài); các file lệnh trong `.claude/skills/` chưa chạy trên GitHub/Railway thật.
- Tên lệnh và cờ của Railway CLI có thể khác theo phiên bản (`redeploy`, `up --detach`...). Chạy
  `railway --help` để đối chiếu và sửa trong `.claude/skills/deploy/SKILL.md` nếu khác.
- Thử lần đầu trên một **PR nháp** và một service **staging** trước khi dùng cho production.
- Hook `guard.py` chặn cả `git -C ...` kể cả lệnh đọc. Nếu thấy phiền, sửa biểu thức trong file đó.

## Cấu trúc

```
CLAUDE.md                 quy tắc chung, luôn được nạp
agent.config.json         repo, lệnh test, service Railway, chính sách merge
docs/LESSONS.md           bài học do bạn duyệt (nạp vào CLAUDE.md)
docs/SCHEDULED_TASKS.md   prompt cho tác vụ chạy hằng ngày
scripts/merge_gate.py     cổng merge (chỉ đọc)
scripts/guard.py          hook chặn lệnh đi vòng
tests/                    kiểm thử cho hai script trên
.claude/settings.json     quyền allow/ask/deny và hook
.claude/skills/<lệnh>/    8 lệnh: pr, merge, ci, deploy, health, standup, deps, rule
```
