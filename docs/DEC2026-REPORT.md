# TWP-DEC2026-01 — отчёт на момент остановки

Дата: 2026-12-11T10:17:07.501883+00:00

**Работа остановлена по прямому указанию владельца. Разработка и испытания не продолжаются.**

**Итог текущего checkpoint: RC2 НЕ ЗАВЕРШЁН. К установке на рабочий Bridge и к релизному одобрению не готов.**
Ни исправление проблемы Android, ни полная приёмка RC2 не заявляются.

## 1. Исходники и сохранённое состояние

| Параметр | Фактическое значение |
| --- | --- |
| Рабочее дерево | `/root/projects/twebproxy/release-prep-v026` |
| Ветка | `release-prep/v0.2.26-beta` |
| Принятый RC1 | `8d7b131d2c1fc0aac3d667aa1a992577de335720` |
| Текущий Git HEAD | `cd5c0540328182a0ae4e18b10697fedf8b7756a7` — roadmap checkpoint владельца |
| Завершённый commit RC2 | Отсутствует; изменения остаются незакоммиченными |
| Целевая версия | `0.9.0-rc2`, числовая версия distribution — `0.9.0` |
| Итоговый ALL-IN-ONE ZIP RC2 | Не сформирован |

Предыдущая работа, история Git и свидетельства RC1 сохранены. Reset, clean, force-push, merge, выпуск Release и развёртывание RC2 на рабочие Entry/Exit не выполнялись.

Изменённые и новые файлы:

- `twebproxy-manager.sh`
- `tools/relay-runtime.py` — новый helper
- `tools/build-distribution.py`
- `updater/engine.py`
- `COMPONENTS.json`, `DISTRIBUTION.json`
- `tests/dec2026/test_relay_runtime.py` — новые тесты
- `tests/stagec1/state-harness.sh` — изоляция нового host-only helper в существующих моделях
- `docs/DEC2026-REPORT.md` — данный отчёт

Публичная документация, полный исходный `SHA256SUMS`, provenance и итоговая упаковка RC2 ещё не завершены. Незакоммиченные файлы оставлены на месте; дополнительно сохранён приватный patch checkpoint. Продолжение возможно без начала проекта заново.

## 2. Проверка инфраструктуры

SSH host identity проверена до аутентификации. Оба отпечатка совпали с ранее подтверждёнными; использовалась строгая проверка ключа хоста.

| Узел | Результат | Наблюдавшееся состояние |
| --- | --- | --- |
| RU Entry | PASS, только чтение | Ubuntu 26.04.1 LTS; сохранён baseline служб и контрольных сумм |
| Foreign Exit | PASS, только чтение | Ubuntu 24.04.5 LTS; сохранён baseline |
| Development | Использован для изолированной разработки | Создана новая disposable Ubuntu 24 KVM VM; маршруты и firewall хоста для этого не менялись |

Рабочий публичный Bridge не обновлялся и не переключался на другие carrier. Сторонняя production-инфраструктура не использовался. Исторический работающий iOS/PC RC1 остаётся контрольной точкой; это не подтверждение нового кандидата.

## 3. Upstream: что установлено

Официальный relay перепроверен через remote HEAD/master. На момент проверки:

- Старый pin: `2873a08806d6e4d84830b9b5c4b0ec0f46af91f8`.
- Текущий официальный HEAD: `c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8`.
- Между ними 14 коммитов; более нового HEAD при проверке не обнаружено.
- Просмотрены полный diff, protocol, Android POC и hardening/lifecycle документация.

Важные изменения: обязательный постоянный token key; переход от legacy carrier tokens; исправления ресурсного учёта при отмене websocket-lanes; ограничение дорогого поиска capability; hardening публичных ответов. Новый `base_path` в Manager не внедрялся.

Новый relay требует приватный 32-байтный ключ. У Manager конфигурация передаётся службе через systemd credentials, поэтому ключ должен согласованно доставляться в credential directory. Простая смена pinned commit недостаточна.

Официальные источники:

- [Полное сравнение relay](https://github.com/telegramdesktop/tproxy-server/compare/2873a08806d6e4d84830b9b5c4b0ec0f46af91f8...c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8)
- [Protocol](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/PROTOCOL.md)
- [Hardening и миграция](https://github.com/telegramdesktop/tproxy-server/blob/c8adb8b7c6b7fc46c12ae3acb68be9070c26a8e8/HARDENING.md)

## 4. Android: выводы и предел доказательств

**Причина декабрьских отказов не установлена.** Нет воспроизведения на проблемном Android-устройстве, позволяющего отделить дефект клиента, WebView, relay, frontend и сети. DPI и Rust engine не объявляются причиной без доказательств.

Просмотрен production исходный код Telegram Android на `4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7` (13.4.6), включая WebProxyTransport, ConnectionsManager, native engine host и настройки аккаунта.

Выявлено:

- Production WEB adapter требует WEB_MESSAGE_LISTENER.
- WEB_MESSAGE_ARRAY_BUFFER используется при наличии; без него предусмотрен Base64 adapter. Отсутствие ArrayBuffer само по себе ещё не доказывает отказ WEB Proxy.
- Выбор Rust MTProto engine выполняется отдельно для аккаунта. Java WEB adapter передаёт native-коду loopback endpoint; утверждение «Rust обходит WEB Proxy» из просмотренного кода не следует.
- Ошибки TLS не обходятся: клиент отменяет соединение.

Физического Android теста и подтверждённого восстановления связи на RC2 нет. Исполняемое browser/emulator испытание Android adapter тоже не завершено. Запрошенные сведения об affected Android build, WebView, сети и ошибке не получены к остановке.

Источники:

- [Production WebProxyTransport](https://github.com/TelegramMessenger/Telegram-Android/blob/4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7/TMessagesProj/src/main/java/org/telegram/utils/proxy/WebProxyTransport.java)
- [ENGINE_MODE](https://github.com/TelegramMessenger/Telegram-Android/blob/4a0740dc2a41e53bbb563eee9dafdcf3999bb8d7/TMessagesProj/jni/tgnet/ENGINE_MODE.md)
- [WebViewFeature](https://developer.android.com/reference/androidx/webkit/WebViewFeature)

## 5. Подготовленные изменения

Это описание текущего кода, **не гарантия его готовности**:

1. Новый runtime helper создаёт persistent token key для каждого instance, проверяет размер/права/ownership, отказывается заменять небезопасный существующий ключ. Ключ передаётся службе через отдельный управляемый systemd drop-in.
2. Для старых carrier tokens предусмотрен явный legacy drain. Автоматического истечения по времени нет. Добавлены CLI `relay-token status|finish HOST` и `relay-rollback` с подтверждением для изменяющих операций.
3. Relay update перенесён в ограниченную PID1-supervised операцию с резервной копией, readiness checks и компенсацией при ошибке; предусмотрен ExecStopPost recovery. Ключ сохраняется при rollback.
4. Install/repair/config generation и удаление instance начали использовать новый helper; чужие drop-in файлы не должны удаляться.
5. В distribution добавлен проверяемый helper и его embedded hash.
6. Добавлено prerelease ordering для RC1 → RC2 при одинаковой числовой версии 0.9.0; stable update discovery не расширялся на prerelease.
7. В генерируемые Caddy snippets добавлено удаление Via header в соответствии с просмотренным upstream hardening. Реальная Caddy совместимость этой правки ещё не проверена.

Топология Bridge, stock MTProxy, carriers, Anti-DPI режимы и исходники Bridge agent/controller не менялись. Полная независимая protected-code comparison этого checkpoint ещё не выполнена.

Промежуточный runtime собран в `/root/twp-dec2026-private/rc2-runtime.tar.gz`.
SHA-256: `2deeed250d782d2008859dc39e394ae7a838df2107aea4ead0f9d5da2481f0a0`.
Это **не итоговый ALL-IN-ONE и не принятый релизный артефакт**.

## 6. Завершённые тесты

| Группа | Результат | Что именно выполнено |
| --- | --- | --- |
| Новый relay runtime / prerelease ordering | PASS | 26 Python tests; root-owned временные файловые fixtures, ответы служб моделируются |
| Distribution updater | PASS | 26 Python tests; изолированные filesystem/process fixtures |
| TUI/Smart Defaults и сопутствующие suites | PASS | `bash tests/tui-smart-defaults/run-local.sh`, exit 0; 81 Python test в шести suites |
| Profile persistence | PASS | 54 assertion существующего C1 fixture |
| Port allocation | PASS | 26 assertion существующего C1 fixture |
| Localization static audit | PASS | 399 bilingual keys, 440 legacy call-sites |
| Localization flow / read-only core | PASS | Оба fixture завершились успешно |
| Bash syntax / ShellCheck error severity | PASS | Проверки в run-local завершились с exit 0 |
| Официальный relay, race tests | PASS | `go test -count=1 -race ./...`, exit 0; пять пакетов с тестами; cmd/tproxy-server без тестов |
| Официальный relay, vet | PASS | `go vet ./...`, exit 0 |
| Сборка relay RC1 и нового relay | PASS | Обе сборки завершились с exit 0 |

Итого: **133 успешно завершённых Python test methods** (26 + 26 + 81), отдельно **80 C1 assertions**, плюс перечисленные Bash/static/Go проверки. Это разные уровни измерения; они не объединяются в искусственный общий PASS count. Полная приёмочная матрица RC2 пока отсутствует.

Модельные результаты не означают real-host, two-VPS или Telegram application acceptance.

## 7. Незавершённые и прерванные проверки

| Проверка | Статус | Причина |
| --- | --- | --- |
| Свежая нормальная Advanced установка RC2 в Ubuntu 24 KVM | NOT_EXECUTED до завершения | Запущена на настоящем clean guest, затем остановлена по указанию владельца; итогового installer result нет |
| Реальные systemd credentials / чтение ключа service user | NOT_EXECUTED | Планировались после установки VM |
| Настоящий RC1 → RC2 relay upgrade / repair / rollback | NOT_EXECUTED | До интеграционной фазы не дошли |
| SIGKILL worker и PID1 ExecStopPost recovery | NOT_EXECUTED | Проверено только моделирование состояния, не реальная авария службы |
| RC2 local и Bridge acceptance | NOT_EXECUTED | Живой Bridge не обновлялся; disposable integration не завершена |
| Четыре carrier на RC2 через настоящий frontend/backend | NOT_EXECUTED | Upstream tests не заменяют эту проверку |
| Новое iOS контрольное испытание RC2 | NOT_EXECUTED | Исторические результаты относятся к RC1 |
| Физический Android / browser adapter / emulator | NOT_EXECUTED | Не завершены |
| Старые C2 relay lifecycle fixtures после замены транзакции | NOT_EXECUTED | Требуют согласования с новым helper; их прежний результат здесь не заявляется |
| Финальная документация, полный source manifest, commit и чистая распаковка ALL-IN-ONE | NOT_EXECUTED | Работа остановлена раньше упаковки |

## 8. Остановка и восстановимость

По указанию владельца:

- Disposable installer `twp-dec2026-clean-install.service` остановлен штатно: stop return code 0; после остановки ActiveState=inactive, SubState=dead.
- Disposable Ubuntu guest получил штатную команду poweroff; return code 0.
- QEMU unit `twp-dec2026-relay-u24.service` после выключения: **inactive/dead, Result=success**.
- Все запущенные локальные тестовые команды завершены; действующих command sessions нет.
- Диск VM и её приватные журналы сохранены; VM не удалялась. Прерванная package/install транзакция перед будущим продолжением потребует проверки состояния.
- Незакоммиченные исходники сохранены. Дополнительный checkpoint patch не заменяет оригинальное рабочее дерево.
- Часть старых выключенных fixture disks ранее сжата без потери данных: перед удалением несжатого дубликата проверен SHA-256 полностью распакованного потока; архивы сохранены. Это не затронуло рабочие VPS.

Санитизированные свидетельства: `/root/projects/twebproxy/dec2026-evidence/`:

- `SSH-PREFLIGHT.json`, `entry-BASELINE.json`, `exit-BASELINE.json`
- `VM-IDENTITY.json`, `STOP-CHECKPOINT.json`
- `relay-runtime-unit.log`, `distribution-regressions.log`, `manager-regressions.log`
- `upstream-go-race.log`, `upstream-go-race-with-node.log`, `upstream-vet.log`, `node-install.log`

Приватные SSH ключи, token keys, proxy secrets, полные private connection links, Telegram credentials и raw Codex history в этот отчёт не включены.

## 9. Вывод

**Рекомендация на этом checkpoint: NO-GO для установки текущего незавершённого RC2 на рабочий Bridge.**

Локальные целевые регрессии зелёные; практическая миграция ключей и реальная клиентская совместимость ещё не доказаны. Не установлен корень Android-отказа. Статус не означает обнаруженную регрессию работающего RC1.

Продолжение разработки, дополнительные испытания, публикация или развёртывание после этой остановки не выполняются без нового указания владельца.
