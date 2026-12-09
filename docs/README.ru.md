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

## Графический установщик 0.3.0-preview.1
Ядро 0.2.1 оставлено без изменений. Скачать тестовую сборку можно из [GitHub Actions](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/installer.yml), раздел Artifacts. Распакуйте архив; на Mac выберите arm64 для Apple Silicon или x64 для Intel, откройте DMG и перенесите приложение в Applications. На Windows запустите EXE x64. Закройте Spotify, затем выберите «Установить / восстановить», «Удалить расширение» или «Проверить CDN». Для установки Spicetify необходим уже установленный Homebrew или winget. Если macOS запретит изменение Spotify, проверьте разрешение на управление приложениями для установщика. Сборки тестовые, без доверенной подписи и нотарификации; не отключайте системную защиту. Проверка SHA256 позволяет выявить повреждение файла, но не заменяет доверенную подпись. Удаление расширения сохраняет Spicetify и другие расширения. Реальная проверка DMG и EXE ещё предстоит.

## Windows preview.2
Первая версия GUI успешно проверена на Windows с обычным Spotify. Новая сборка закрывает Spotify только после подтверждения (при необходимости принудительно), проверяет Microsoft Store и наличие prefs, отображает статус конфигурации, позволяет запустить Spotify и скопировать журнал. Store-версию не удаляет автоматически. Кодировка PowerShell переведена на UTF-8; сторонний вывод может отличаться. [Сборка Windows](https://github.com/MoRdA222/spotify-cdn-fix/actions/workflows/windows-preview.yml). Ядро 0.2.1 неизменно. Сборку macOS пока не обновляем.
