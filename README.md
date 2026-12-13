# Telegram AI bot (Python + Groq)

Минимальный Telegram-бот с облачной моделью через Groq API, режим long polling, краткая история диалога в памяти и команда `/reset`.

## Секреты — важно

**Не присылайте Telegram-токен или ключ Groq в чат.** Создайте `.env` непосредственно на VPS. Если токен когда-либо уже публиковали, отзовите его у BotFather и создайте новый. Не добавляйте `.env` в Git.

## 1. Получите ключи

1. В Telegram откройте `@BotFather`, выполните `/newbot` и сохраните выданный токен.
2. Создайте API key в консоли Groq: <https://console.groq.com/keys>. Бесплатный план имеет ограничения по использованию; лимиты могут меняться. Проверьте актуальную квоту в своей консоли.

## 2. Разместите папку на Ubuntu/Debian VPS

Загрузите каталог `telegram-ai-bot` на сервер, затем выполните:

```bash
cd telegram-ai-bot
sudo apt update
sudo apt install -y python3 python3-venv
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
chmod 600 .env
```

В `.env` замените `TELEGRAM_BOT_TOKEN` и `GROQ_API_KEY` на значения из соответствующих консолей. Сам файл секретов не отправляйте и не загружайте в Git.

## 3. Запустите и проверьте

```bash
. .venv/bin/activate
python bot.py
```

Откройте бота в Telegram, нажмите Start и отправьте сообщение. Остановить процесс можно сочетанием `Ctrl+C`.

## Деплой на Fly.io без команд в терминале (через GitHub Actions)

Этот вариант всё равно требует аккаунты GitHub и Fly.io, а также ввода секретов владельцем. **Не отправляйте токены в чат и не кладите их в файлы проекта.**

1. Создайте приватный репозиторий на GitHub и загрузите в него файлы проекта, включая `.github/workflows/deploy-fly.yml`. Ветка должна называться `main`.
2. В Fly.io создайте/откройте личную организацию и создайте токен организации в разделе Tokens. Это секрет для автоматической публикации; не присылайте его никому.
3. В GitHub откройте репозиторий: **Settings → Secrets and variables → Actions → New repository secret**. Добавьте четыре секрета:
   - `FLY_API_TOKEN` — токен Fly.io;
   - `FLY_APP_NAME` — уникальное имя приложения, только латиница в нижнем регистре, цифры и дефисы;
   - `TELEGRAM_BOT_TOKEN` — токен, который вы сами получили у `@BotFather`;
   - `GROQ_API_KEY` — ключ, который вы сами создали в Groq Console.
4. Откройте вкладку **Actions** и запустите **Deploy Telegram bot to Fly.io** через **Run workflow**. Дальше workflow создаёт приложение, копирует секреты в Fly и разворачивает бота. После этого новые изменения в `main` запускают обновление автоматически.

В Fly.io нет гарантированно бесплатного постоянно работающего тарифа для новых аккаунтов. Сначала проверьте условия пробного периода и биллинга в своей панели, прежде чем запускать постоянно работающую машину.

## Автозапуск через systemd

Для постоянной работы создайте сервис, подставив абсолютный путь к папке проекта и имя Linux-пользователя:

```ini
[Unit]
Description=Telegram AI bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=YOUR_LINUX_USER
WorkingDirectory=/ABSOLUTE/PATH/telegram-ai-bot
ExecStart=/ABSOLUTE/PATH/telegram-ai-bot/.venv/bin/python /ABSOLUTE/PATH/telegram-ai-bot/bot.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Сохраните как `/etc/systemd/system/telegram-ai-bot.service`, заменив `YOUR_LINUX_USER` и пути, затем:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now telegram-ai-bot
sudo systemctl status telegram-ai-bot
sudo journalctl -u telegram-ai-bot -f
```

## Настройка

- Измените `SYSTEM_PROMPT` в `.env`, чтобы задать характер/назначение бота.
- `GROQ_MODEL` меняет модель; идентификаторы и бесплатная доступность могут меняться — проверяйте список моделей и лимиты в Groq Console.
- Контекст хранится только в памяти и сбрасывается при перезапуске. `/reset` очищает диалог текущего чата.
- Для пользовательского сценария с приватными переписками добавьте ограничение доступа по Telegram user ID и/или постоянное хранилище.
