# СтримКипу · Frontend

React 19, TypeScript, React Router и Tailwind CSS. Команды запускаются из корня проекта с настроенным окружением Docker Compose.

```sh
docker compose up -d --build
docker compose exec -T frontend yarn typecheck
docker compose exec -T frontend yarn lint
docker compose exec -T -e CI=true frontend yarn test --watchAll=false --runInBand
docker compose exec -T -e CI=true -e BUILD_PATH=/tmp/release frontend yarn build
```

После изменения package.json, yarn.lock или Dockerfile пересоберите образ. Исходники src подключены отдельным томом.

REACT_APP_API_URL задаёт адрес Django, доступный браузеру. REACT_APP_RECAPTCHA_SITE_KEY содержит публичный ключ. Секреты в переменные REACT_APP_* помещать нельзя.

## Устройство

- services/catalog.ts объединяет одновременные запросы каталога.
- services/api.ts содержит типы ответов и операции с профилем, фильмами, отзывами и комментариями.
- services/session.ts уведомляет компоненты об изменениях сессии. Права проверяет Django.
- services/auth.ts управляет входом и обновлением сессии через cookie.
- MoviePlayer использует HTML video, запрос HEAD и водяной знак. Для проверки требуется доступный в браузере MP4.

## Совместимость

При сборке Docker применяется webpack-dev-server.patch для react-scripts 5.0.1. Он переносит обработчики dev-сервера в setupMiddlewares, сохраняя порядок выполнения. Сборка прервётся при несовместимом изменении конфигурации. При обновлении react-scripts пересмотрите патч. При запуске через yarn start вне Docker исходный пакет может выдавать два предупреждения об устаревших обработчиках.

При сравнении сборок учитывайте отдельный модуль zxcvbn. Он загружается при вводе пароля в форме регистрации.
