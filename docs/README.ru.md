# Spotify CDN Fix

Неофициальное расширение Spicetify для восстановления обложек Spotify. Подменяет HTTPS-адреса изображений i.scdn.co на image-cdn-ak.spotifycdn.com, при ошибке IMG пробует image-cdn-fa.spotifycdn.com. Не меняет DNS, роутер, учётную запись или системный прокси.

## Установка
Установите обычный десктопный Spotify, запустите его один раз, полностью закройте. Клонируйте репозиторий с доступом к нему. Из корня проекта:
- macOS: `bash scripts/install-macos.sh` (Homebrew необходим для автоматической установки Spicetify).
- Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install-windows.ps1` (winget, не версия Spotify из Microsoft Store).
- При запросе macOS разрешите терминалу управление приложениями и перезапустите терминал. Не отключайте SIP.

## Проверка
Отключите VPN, запустите Spotify, откройте незнакомые альбомы. Для диагностики: `spicetify enable-devtools`, затем Cmd+Option+I / Ctrl+Shift+I и вручную `spotifyCdnFix.report()`. Счётчики замен и загрузок различаются: это не процент успешности.

## Обновление и удаление
После обновления Spotify закройте приложение и выполните `spicetify backup apply`; при несовместимости обновите Spicetify. Автоматической фоновой службы нет.
Удаление только расширения: `bash scripts/uninstall-macos.sh` либо `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\uninstall-windows.ps1`. Полный возврат оригинального клиента: `spicetify restore`.

v0.1.0 проверена на macOS. v0.2.0 требует живых тестов на обеих ОС. Некоторые нативные и CSS-запросы могут не перехватываться. Зависим от доступности альтернативных CDN.
