# Getting Started / Пошаговая инструкция

Connect an AI model to your PocketOption account so it can analyse the market and
place trades. Follow the steps **exactly**. English first, **Русский ниже**.

> ⚠️ **Demo first.** Real-money trading is OFF by default. Binary options are
> high-risk and negative-expectation. Never share your session token or your
> `sessions/` folder — they give full access to your account.

---

# 🇬🇧 English

Everything below is for **Windows (PowerShell)** — that's the common case. macOS/Linux
differences are noted at the very end.

## Step 0 — Install Python (once)
1. Go to https://python.org/downloads → download Python **3.11, 3.12, or 3.13** (not 3.14 yet — a couple of optional parts need ≤ 3.13).
2. Run the installer. **On the first screen, tick “Add python.exe to PATH.”** Then
   click *Install Now*.
3. Open PowerShell and check it:
```powershell
python --version
```
You should see something like `Python 3.12.x`. If you get an error, reinstall and make
sure you ticked *Add to PATH*.

## Step 1 — Put the project on your computer
Put the project folder on your Desktop and rename it simply, e.g. `pocket-option`.
So the path is like: `C:\Users\YOURNAME\Desktop\pocket-option`
(replace `YOURNAME` with your Windows user name everywhere below).

Inside that folder you should see the `cmp_server_pocket_option_2026` folder and files like
`run_gpt.py`, `requirements.txt`.

## Step 2 — Open PowerShell inside that folder
1. Open the `pocket-option` folder in File Explorer.
2. Click the address bar, type `powershell`, press Enter.
3. A blue window opens. The line should end with `...\Desktop\pocket-option>`.

## Step 3 — Create the environment and install everything
Copy these **one line at a time**, press Enter after each:
```powershell
python -m venv .venv
```
```powershell
.\.venv\Scripts\Activate.ps1
```
Now the line should start with `(.venv)`. If you get a red error about “running
scripts is disabled”, run this once, then repeat the activate line above:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
Then install the dependencies:
```powershell
python -m pip install -r requirements.txt
```
Wait for it to finish (a minute or two).

## Step 4 — Get your PocketOption SSID
The SSID is your login session. Here's how to copy it:
1. Open your browser, go to **pocketoption.com**, log in.
2. Switch to the **Demo** account (top of the page, where the balance is).
3. Press **F12** to open developer tools.
4. Click the **Network** tab. In the filter box type: `websocket`
5. Refresh the page (**F5**).
6. Click the line that appears named `socket.io/?EIO=4...`
7. Click the **Messages** (or **Сообщения**) sub-tab.
8. Find a line that starts with:  `42["auth",{"session":...`
   - It must contain **`session`**, **`isDemo`**, **`platform`**.
   - Do NOT pick the one with `sessionToken`, `lang`, `currentUrl` — that's the wrong one.
9. **Right-click that line → Copy → Copy message** (or just select the text and copy).

You now have something like this (this is just an EXAMPLE — use YOUR own):
```
42["auth",{"session":"abc123yourrealsession","isDemo":1,"uid":12345678,"platform":2,"isFastHistory":true,"isOptimized":true}]
```
Keep it on your clipboard / paste it into Notepad for a moment. You'll use it below.

> The SSID expires after a while. If later you get an “auth” / “NotAuthorized”
> error, just repeat Step 4 to grab a fresh one.

## Step 5 — First, test that it works (no trading, just data)
Before connecting any AI, run this quick check. **All commands go into the same
PowerShell window** (the one showing `(.venv)`). Replace the SSID with your own:
```powershell
$env:PO_SSID='42["auth",{"session":"PASTE_YOUR_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python example_candles.py
```
- If it prints your **balance, candles and live prices** → everything works, go on.
- If you see an error → fix it now (usually an expired SSID — redo Step 4). See
  TROUBLESHOOTING.md.

This file (`example_candles.py`) only reads data — it does NOT place any trades, so
it's safe to run.

## Step 6 — Pick how you'll run it

You have two paths. **Path A = Claude** (config file). **Path B = GPT / Grok / other**
(a command). Do whichever you want.

---

### PATH A — Use with Claude Code / Claude Desktop

Claude reads a **config file** — and it's a **different file** for the two apps:
- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json`
- **Claude Code:** `%USERPROFILE%\.claude.json`

The block below builds the config and **writes it to the right file for you**. It fills in
your user name, **auto-escapes the SSID** (so the quotes inside it don't break the file),
and backs up any existing config. You only paste your SSID.

1. In the SAME PowerShell window, paste your **raw** SSID between the quotes on the first
   line (exactly as copied — no escaping), then run the **whole** block. It's set for
   **Claude Desktop**; for **Claude Code**, swap the one `$cfg` line as the comment shows.

```powershell
# paste your RAW SSID here, exactly as copied (leave the single quotes):
$ssid = '42["auth",{"session":"PASTE_YOURS","isDemo":1,"uid":123,"platform":2}]'

# Claude DESKTOP (default). For Claude CODE, comment this out and use the next line:
$cfg  = "$env:APPDATA\Claude\claude_desktop_config.json"
# $cfg = "$env:USERPROFILE\.claude.json"

$proj = "$env:USERPROFILE\Desktop\pocket-option"
New-Item -ItemType Directory -Force -Path (Split-Path $cfg) | Out-Null
if (Test-Path $cfg) { Copy-Item $cfg "$cfg.bak" -Force }   # back up an existing config
@{ mcpServers = @{ pocketoption = @{
     command = "$proj\.venv\Scripts\python.exe"
     args    = @("-m","cmp_server_pocket_option_2026.mcp_server")
     cwd     = $proj
     env     = @{ PO_SSID = $ssid; PO_ALLOW_REAL = "0"; AGENT_NAME = "claude" }
} } } | ConvertTo-Json -Depth 6 | Out-File -FilePath $cfg -Encoding utf8
Write-Host "Saved to $cfg"
```

2. Check it saved:
```powershell
Get-Content $cfg
```
The quotes inside the SSID show as `\"` — that's correct (safely escaped).

3. **Fully quit and reopen Claude.** Desktop: right-click the tray icon -> **Exit** (not
   just the window). Code: close and reopen the terminal.

4. In Claude, ask: **"What PocketOption tools do you have?"** — it should list them. Then:
   **"Show my balance and the top 5 OTC pairs by payout."**

> **Simplest of all — no SSID in the config.** If you did the **auto-login** step (below),
> delete the `PO_SSID` line from the block above — Claude uses your saved `sessions/` login,
> which also keeps your token out of a plain file.

> **Claude Desktop can't see it?** If you installed Desktop from the **Microsoft Store**, its
> real config sits in a hidden per-package folder, so the file above may be ignored. Reliable
> fix: in Claude Desktop open **Settings -> Developer -> Edit Config** — that opens the exact
> file the app uses. Copy your JSON with `Get-Content $cfg` and paste it there.

> If you already had other MCP servers, this **replaced** them — your old file was saved as
> `<name>.bak`. Restore or merge from it if needed.

> ⚠️ Claude Code/Desktop must reach Anthropic; it is **not available in some regions (e.g.
> Russia)** — there, use Path B instead.

---

### PATH B — Use with GPT, Grok, or another model (a single command)

First get an API key from your provider:
- **GPT:** https://platform.openai.com → API keys → create key (looks like `sk-...`)
- **Grok:** https://console.x.ai → API keys (looks like `xai-...`)

Then, in the SAME PowerShell window, paste ONE of these — **replacing the key and the
SSID** with your own (keep the quotes):

**GPT:**
```powershell
$env:OPENAI_API_KEY='sk-PASTE_YOUR_OPENAI_KEY'
$env:PO_SSID='42["auth",{"session":"PASTE_YOUR_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_gpt.py
```

**Grok:**
```powershell
$env:XAI_API_KEY='xai-PASTE_YOUR_XAI_KEY'
$env:PO_SSID='42["auth",{"session":"PASTE_YOUR_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_grok.py
```

**Any other model (example: DeepSeek):**
```powershell
$env:LLM_BASE_URL='https://api.deepseek.com/v1'
$env:LLM_API_KEY='sk-PASTE_YOUR_KEY'
$env:LLM_MODEL='deepseek-chat'
$env:PO_SSID='42["auth",{"session":"PASTE_YOUR_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_any.py
```

After it prints `Connected.`, just type your request, e.g.:
**“Show my balance and the top 5 OTC pairs by payout.”** Type `exit` to quit.

> **Choose the model.** Each runner defaults to a current model but lets you pick another
> with one variable — set it in the SAME window *before* the run command:
> - **GPT:** `$env:OPENAI_MODEL='gpt-5.6'` (default). Others: `gpt-5.6-terra`,
>   `gpt-5.6-luna` (cheaper), or `gpt-5.5`.
> - **Grok:** `$env:GROK_MODEL='grok-4.5'` (default). Others: `grok-4.3`, `grok-4-1-fast`.
> - **Any (run_any.py):** you already set `$env:LLM_MODEL=...` above.
>
> Use exactly the model IDs your provider lists — an unknown name returns a "model not
> found" error.

---

## Optional — skip copying the SSID by hand (auto-login)
If you don't want to repeat Step 4 each time, let a browser capture it:
```powershell
pip install playwright
playwright install chromium
python -m cmp_server_pocket_option_2026.auth
```
Log in when the browser opens — the session saves to `sessions/`. After that you can
**leave out `PO_SSID`** in the commands above (and out of the Claude config), and it
uses the saved session automatically.

## Optional — TradingView data (for real, non-OTC pairs)
Install `uv` from https://astral.sh/uv, then:
- **Path A (Claude):** the config already can include a `tradingview` block — see
  `claude_config_example.json`.
- **Path B (runners):** add this line before running:
```powershell
$env:ENABLE_TRADINGVIEW='1'
```

## macOS / Linux differences
- Use `python3` instead of `python`.
- Activate the venv with: `source .venv/bin/activate`
- Set variables with `export`, e.g.: `export OPENAI_API_KEY='sk-...'` and
  `export PO_SSID='42["auth",{...}]'`
- The Claude config lives at: `~/Library/Application Support/Claude/claude_desktop_config.json`
  (Desktop) or `~/.claude.json` (Code).

## Problems?
Open **TROUBLESHOOTING.md**. 90% of issues: expired SSID (redo Step 4), a typo in the
config, or the wrong Python (make sure `(.venv)` shows in your prompt).

---

# 🇷🇺 Русский

Всё ниже — для **Windows (PowerShell)**, это самый частый случай. Отличия для
macOS/Linux — в самом конце.

## Шаг 0 — Установить Python (один раз)
1. Зайди на https://python.org/downloads → скачай Python **3.11, 3.12 или 3.13** (не 3.14 — часть опциональных компонентов требует ≤ 3.13).
2. Запусти установщик. **На первом экране поставь галочку «Add python.exe to PATH».**
   Затем нажми *Install Now*.
3. Открой PowerShell и проверь:
```powershell
python --version
```
Должно показать `Python 3.12.x` или похоже. Если ошибка — переустанови и убедись, что
поставил галочку *Add to PATH*.

## Шаг 1 — Положи проект на компьютер
Положи папку проекта на Рабочий стол и назови просто, например `pocket-option`.
Путь получится вида: `C:\Users\ИМЯ\Desktop\pocket-option`
(везде ниже заменяй `ИМЯ` на своё имя пользователя Windows).

Внутри этой папки должны быть папка `cmp_server_pocket_option_2026` и файлы вроде `run_gpt.py`,
`requirements.txt`.

## Шаг 2 — Открой PowerShell внутри этой папки
1. Открой папку `pocket-option` в проводнике.
2. Кликни в адресную строку, впиши `powershell`, нажми Enter.
3. Откроется синее окно. Строка должна заканчиваться на `...\Desktop\pocket-option>`.

## Шаг 3 — Создай окружение и всё установи
Вставляй **по одной строке**, после каждой — Enter:
```powershell
python -m venv .venv
```
```powershell
.\.venv\Scripts\Activate.ps1
```
Теперь строка должна начинаться с `(.venv)`. Если красная ошибка про «running scripts
is disabled» — выполни один раз команду ниже и повтори строку активации:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
Потом установи зависимости:
```powershell
python -m pip install -r requirements.txt
```
Дождись окончания (минута-две).

## Шаг 4 — Достань свой SSID из PocketOption
SSID — это твоя сессия входа. Как скопировать:
1. Открой браузер, зайди на **pocketoption.com**, залогинься.
2. Переключись на **Демо**-счёт (вверху страницы, где баланс).
3. Нажми **F12** — откроются инструменты разработчика.
4. Открой вкладку **Network**. В поле фильтра впиши: `websocket`
5. Обнови страницу (**F5**).
6. Кликни на появившуюся строку `socket.io/?EIO=4...`
7. Открой под-вкладку **Messages** (**Сообщения**).
8. Найди строку, начинающуюся с:  `42["auth",{"session":...`
   - В ней должны быть **`session`**, **`isDemo`**, **`platform`**.
   - НЕ бери ту, где `sessionToken`, `lang`, `currentUrl` — это не та.
9. **Правой кнопкой по строке → Copy → Copy message** (или выдели текст и скопируй).

Получится примерно такое (это ПРИМЕР — используй СВОЁ):
```
42["auth",{"session":"abc123твояреальнаясессия","isDemo":1,"uid":12345678,"platform":2,"isFastHistory":true,"isOptimized":true}]
```
Держи это в буфере / вставь на минуту в Блокнот. Дальше понадобится.

> SSID через время протухает. Если позже увидишь ошибку «auth» / «NotAuthorized» —
> просто повтори Шаг 4 и достань свежий.

## Шаг 5 — Сначала проверь, что всё работает (без торговли, только данные)
Перед подключением любой модели запусти быструю проверку. **Все команды вставляются в
то же окно PowerShell** (где видно `(.venv)`). Подставь свой SSID:
```powershell
$env:PO_SSID='42["auth",{"session":"ВСТАВЬ_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python example_candles.py
```
- Если вывелись **баланс, свечи и живые цены** → всё работает, идём дальше.
- Если ошибка → чини сейчас (чаще всего протух SSID — повтори Шаг 4). Смотри
  TROUBLESHOOTING.md.

Этот файл (`example_candles.py`) только читает данные — он НЕ открывает сделок, запускать
безопасно.

## Шаг 6 — Выбери, как запускать

Есть два пути. **Путь A = Claude** (файл конфига). **Путь B = GPT / Grok / другая**
(команда). Делай любой.

---

### ПУТЬ A — Подключить к Claude Code / Claude Desktop

Claude читает **файл конфига** — и он **разный** для двух приложений:
- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json`
- **Claude Code:** `%USERPROFILE%\.claude.json`

Блок ниже собирает конфиг и **сам пишет его в нужный файл**. Он подставляет имя
пользователя, **сам экранирует SSID** (чтобы кавычки внутри не сломали файл) и делает
резервную копию старого конфига. Тебе нужно только вставить SSID.

1. В ТОМ ЖЕ окне PowerShell вставь **сырой** SSID между кавычек в первой строке (ровно как
   скопировал — без экранирования) и запусти **весь** блок. Он настроен на **Claude Desktop**;
   для **Claude Code** поменяй одну строку `$cfg`, как указано в комментарии.

```powershell
# вставь СЮДА свой SSID ровно как скопировал (одинарные кавычки не трогай):
$ssid = '42["auth",{"session":"ВСТАВЬ_СВОЙ","isDemo":1,"uid":123,"platform":2}]'

# Claude DESKTOP (по умолчанию). Для Claude CODE закомментируй эту строку и раскомментируй следующую:
$cfg  = "$env:APPDATA\Claude\claude_desktop_config.json"
# $cfg = "$env:USERPROFILE\.claude.json"

$proj = "$env:USERPROFILE\Desktop\pocket-option"
New-Item -ItemType Directory -Force -Path (Split-Path $cfg) | Out-Null
if (Test-Path $cfg) { Copy-Item $cfg "$cfg.bak" -Force }   # резервная копия старого конфига
@{ mcpServers = @{ pocketoption = @{
     command = "$proj\.venv\Scripts\python.exe"
     args    = @("-m","cmp_server_pocket_option_2026.mcp_server")
     cwd     = $proj
     env     = @{ PO_SSID = $ssid; PO_ALLOW_REAL = "0"; AGENT_NAME = "claude" }
} } } | ConvertTo-Json -Depth 6 | Out-File -FilePath $cfg -Encoding utf8
Write-Host "Сохранено в $cfg"
```

2. Проверь, что сохранилось:
```powershell
Get-Content $cfg
```
Кавычки внутри SSID покажутся как `\"` — это правильно (безопасно экранировано).

3. **Полностью закрой и снова открой Claude.** Desktop: правой кнопкой по значку в трее ->
   **Exit** (не просто окно). Code: закрой и открой терминал заново.

4. В Claude напиши: **«Какие у тебя инструменты pocketoption?»** — он их перечислит. Потом:
   **«Покажи мой баланс и топ-5 OTC пар по выплате».**

> **Самый простой вариант — вообще без SSID в конфиге.** Если сделал шаг **автологина**
> (ниже), удали строку `PO_SSID` из блока выше — Claude возьмёт сохранённую сессию из
> `sessions/`, и токен не будет лежать в открытом файле.

> **Claude Desktop не видит?** Если ставил Desktop из **Microsoft Store**, его настоящий
> конфиг лежит в скрытой папке пакета, и файл выше может игнорироваться. Надёжный способ: в
> Claude Desktop открой **Settings -> Developer -> Edit Config** — откроется тот самый файл,
> который читает приложение. Скопируй свой JSON (`Get-Content $cfg`) и вставь туда.

> Если у тебя уже были другие MCP-серверы, эта команда их **заменила** — старый файл сохранён
> как `<name>.bak`. Восстанови или объедини из него при необходимости.

> ⚠️ Claude Code/Desktop должен иметь доступ к Anthropic; он **недоступен в некоторых регионах
> (например, в России)** — там используй Путь B.

---

### ПУТЬ B — Подключить GPT, Grok или другую модель (одна команда)

Сначала получи API-ключ у провайдера:
- **GPT:** https://platform.openai.com → API keys → создать ключ (вида `sk-...`)
- **Grok:** https://console.x.ai → API keys (вида `xai-...`)

Затем в ТОМ ЖЕ окне PowerShell вставь ОДИН из блоков ниже — **заменив ключ и SSID** на
свои (кавычки не трогай):

**GPT:**
```powershell
$env:OPENAI_API_KEY='sk-ВСТАВЬ_СВОЙ_КЛЮЧ_OPENAI'
$env:PO_SSID='42["auth",{"session":"ВСТАВЬ_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_gpt.py
```

**Grok:**
```powershell
$env:XAI_API_KEY='xai-ВСТАВЬ_СВОЙ_КЛЮЧ_XAI'
$env:PO_SSID='42["auth",{"session":"ВСТАВЬ_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_grok.py
```

**Любая другая модель (пример: DeepSeek):**
```powershell
$env:LLM_BASE_URL='https://api.deepseek.com/v1'
$env:LLM_API_KEY='sk-ВСТАВЬ_КЛЮЧ'
$env:LLM_MODEL='deepseek-chat'
$env:PO_SSID='42["auth",{"session":"ВСТАВЬ_SSID","isDemo":1,"uid":123,"platform":2,"isFastHistory":true,"isOptimized":true}]'
python run_any.py
```

Когда напишет `Connected.` — просто пиши свой запрос, например:
**«Покажи мой баланс и топ-5 OTC пар по выплате».** Для выхода набери `exit`.

> **Выбор модели.** Каждый раннер по умолчанию берёт актуальную модель, но её можно
> сменить одной переменной — задай её в ТОМ ЖЕ окне *перед* командой запуска:
> - **GPT:** `$env:OPENAI_MODEL='gpt-5.6'` (по умолчанию). Другие: `gpt-5.6-terra`,
>   `gpt-5.6-luna` (дешевле) или `gpt-5.5`.
> - **Grok:** `$env:GROK_MODEL='grok-4.5'` (по умолчанию). Другие: `grok-4.3`, `grok-4-1-fast`.
> - **Любая (run_any.py):** модель ты уже задал выше через `$env:LLM_MODEL=...`.
>
> Указывай ровно те id моделей, что перечислены у твоего провайдера — неизвестное имя
> вернёт ошибку «model not found».

---

## Опционально — не копировать SSID вручную (автологин)
Чтобы не повторять Шаг 4 каждый раз, дай браузеру захватить сессию:
```powershell
pip install playwright
playwright install chromium
python -m cmp_server_pocket_option_2026.auth
```
Залогинься в открывшемся браузере — сессия сохранится в `sessions/`. После этого можно
**не указывать `PO_SSID`** в командах выше (и в конфиге Claude), будет использоваться
сохранённая сессия.

## Опционально — данные TradingView (для обычных, не-OTC пар)
Установи `uv` с https://astral.sh/uv, затем:
- **Путь A (Claude):** в конфиге можно оставить блок `tradingview` — см.
  `claude_config_example.json`.
- **Путь B (runner'ы):** добавь строку перед запуском:
```powershell
$env:ENABLE_TRADINGVIEW='1'
```

## Отличия для macOS / Linux
- Используй `python3` вместо `python`.
- Активация окружения: `source .venv/bin/activate`
- Переменные задаются через `export`, например: `export OPENAI_API_KEY='sk-...'` и
  `export PO_SSID='42["auth",{...}]'`
- Конфиг Claude лежит в: `~/Library/Application Support/Claude/claude_desktop_config.json`
  (Desktop) или `~/.claude.json` (Code).

## Проблемы?
Открой **TROUBLESHOOTING.md**. 90% проблем: протухший SSID (повтори Шаг 4), опечатка в
конфиге или не тот Python (проверь, что в строке есть `(.venv)`).
