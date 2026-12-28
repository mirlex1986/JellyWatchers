"""English UI phrases for jellywatchers/web.py, setup and login pages."""

EN_PHRASES = {'Нет данных': 'No data',
 'просмотров': 'plays',
 'зрителей': 'viewers',
 'Актёры': 'Actors',
 'Все библиотеки': 'All libraries',
 'Все пользователи': 'All users',
 'Закрыть': 'Close',
 'Люди': 'People',
 'Медиатека': 'Library',
 'Настройки': 'Settings',
 'Свернуть': 'Collapse',
 'тайтлов': 'titles',
 'История': 'History',
 'Итоги': 'Wrapped',
 'НЕТ В МЕДИАТЕКЕ': 'NOT IN LIBRARY',
 'Не сохранилось:': 'Not saved:',
 'Никто не смотрел': 'No one watched',
 'Обзор': 'Overview',
 'Ошибка списка:': 'List error:',
 'Ошибка:': 'Error:',
 'Пользователи': 'Users',
 'Сбросить': 'Reset',
 'Сервер': 'Server',
 'Сессии': 'Sessions',
 'Сохранить': 'Save',
 'Сохраняю…': 'Saving…',
 'Тип': 'Type',
 'зритель': 'viewer',
 'зрителя': 'viewers',
 'нет в медиатеке': 'not in library',
 'показывать удалённые': 'show deleted',
 'просмотр': 'play',
 'просмотра': 'plays',
 'размер': 'size',
 '← На главную': '← Home',
 '${d} д ${h} ч': '${d}d ${h}h',
 '${h} ч ${m} мин': '${h}h ${m}m',
 '${h}ч': '${h}h',
 '${h}ч ${m}м': '${h}h ${m}m',
 '${m} мин': '${m} min',
 '${m}м': '${m}m',
 'Активность': 'Activity',
 'Библиотека': 'Library',
 'Библиотеки': 'Libraries',
 'Блоки на главной': 'Dashboard blocks',
 'Время': 'Time',
 'Все': 'All',
 'Все годы': 'All years',
 'Все жанры': 'All genres',
 'Год': 'Year',
 'Годовой отчёт': 'Year in review',
 'Ещё': 'More',
 'Жанры': 'Genres',
 'Качество': 'Quality',
 'Клиенты и устройства': 'Clients and devices',
 'Контент': 'Content',
 'Лучший день': 'Best day',
 'Настройки страницы': 'Page settings',
 'Ничего не найдено': 'Nothing found',
 'Обновить': 'Refresh',
 'Открыть весь список': 'Open full list',
 'Ошибка деталей:': 'Details error:',
 'Ошибка загрузки:': 'Load error:',
 'Ошибка загрузки: ${esc(e.message)}': 'Load error: ${esc(e.message)}',
 'Ошибка: ${esc(e.message)}': 'Error: ${esc(e.message)}',
 'По названию': 'By name',
 'По последнему просмотру': 'By last played',
 'Показать ещё': 'Show more',
 'Пользователь': 'User',
 'Просмотров': 'Plays',
 'Самые популярные дни': 'Most popular days',
 'Сейчас играет': 'Now playing',
 'Сериал': 'Series',
 'Сериалы': 'Series',
 'Эпизод': 'Episode',
 'Смотрят больше всего': 'Most watched',
 'Сортировка': 'Sort',
 'Сохранено': 'Saved',
 'Список пуст': 'List is empty',
 'Суммарное время по просмотрам с известной длительностью': 'Total time from plays with known duration',
 'Устройство': 'Device',
 'Фильм': 'Movie',
 'Фильмы': 'Movies',
 'активность по дням': 'activity by day',
 'выключены': 'off',
 'день': 'day',
 'дней': 'days',
 'дня': 'days',
 'ещё не синхронизировано': 'not synced yet',
 'н/д': 'n/a',
 'обновлено ${clock(data.updated_at)}': 'updated ${clock(data.updated_at)}',
 'тайтл': 'title',
 'тайтла': 'titles',
 '${(n/1048576).toFixed(1)} МБ': '${(n/1048576).toFixed(1)} MB',
 '${(n/1073741824).toFixed(1)} ГБ': '${(n/1073741824).toFixed(1)} GB',
 '${(n/1099511627776).toFixed(2)} ТБ': '${(n/1099511627776).toFixed(2)} TB',
 '${Math.round(n)} Б': '${Math.round(n)} B',
 '${Math.round(n/1024)} КБ': '${Math.round(n/1024)} KB',
 '${active} из ${totalDays}': '${active} of ${totalDays}',
 '${cap(r.genre)}: ${r.plays} · ${r.users} чел. · ${r.share}%': '${cap(r.genre)}: ${r.plays} · ${r.users} viewers · ${r.share}%',
 '${d}д${h?': '${d}d${h?',
 '${esc(prefix)}${esc(day(r.day))}: ${humanHours(r.hours)} / ${esc(r.plays)} просмотров': '${esc(prefix)}${esc(day(r.day))}: '
                                                                                          '${humanHours(r.hours)} / ${esc(r.plays)} plays',
 '${esc(r.episodes||0)} просмотренных эпизодов · ${shortHours(r.hours)}': '${esc(r.episodes||0)} watched episodes · ${shortHours(r.hours)}',
 '${esc(r.label)}: ${esc(r.plays)} просмотров / ${humanHours(r.hours)}': '${esc(r.label)}: ${esc(r.plays)} plays / ${humanHours(r.hours)}',
 '${esc(r.month)}: ${esc(n)} просмотров': '${esc(r.month)}: ${esc(n)} plays',
 '${esc(r.name)}: ${humanHours(r.hours)} · ${esc(r.plays)} просмотров${extra}': '${esc(r.name)}: ${humanHours(r.hours)} · ${esc(r.plays)} '
                                                                                'plays${extra}',
 '${esc(r.plays)} · ${esc(r.users)} чел.': '${esc(r.plays)} · ${esc(r.users)} viewers',
 '${esc(r.plays)} просм. · ${esc(r.titles||0)} тайтл. · ${time}': '${esc(r.plays)} plays · ${esc(r.titles||0)} titles · ${time}',
 '${esc(r.plays)} просмотров': '${esc(r.plays)} plays',
 '${esc(r.share)}% времени': '${esc(r.share)}% of time',
 '${esc(r.viewers)} зрит.': '${esc(r.viewers)} viewers',
 '${esc(r.viewers)} зрит. · ${dateRu(r.last_played)}': '${esc(r.viewers)} viewers · ${dateRu(r.last_played)}',
 '${esc(s.transcodes??0)} из ${esc(s.plays??0)} просмотров с транскодированием': '${esc(s.transcodes??0)} of ${esc(s.plays??0)} plays '
                                                                                 'transcoded',
 '${fmtBytes(v.free)} свободно · ${esc(pct)}%': '${fmtBytes(v.free)} free · ${esc(pct)}%',
 '${h} ч': '${h}h',
 '${members.length} записей': '${members.length} entries',
 '${n}с': '${n}s',
 '${r.name}: ${label}, ${u} чел.': '${r.name}: ${label}, ${u} viewers',
 '${r.segments} отрезка': '${r.segments} segments',
 '${shortHours(r.hours)} · ${esc(r.plays)} · ${esc(r.users)} чел.': '${shortHours(r.hours)} · ${esc(r.plays)} · ${esc(r.users)} viewers',
 '${totalDays?Math.round(active/totalDays*100):0}% месяца': '${totalDays?Math.round(active/totalDays*100):0}% of month',
 '${u} чел.': '${u} viewers',
 '${w.play_count} раз': '${w.play_count} times',
 '${w.watched_episodes||0} из ${w.total_episodes||0} серий': '${w.watched_episodes||0} of ${w.total_episodes||0} episodes',
 ',/ошибк/i.test(statusText));': ',/error/i.test(statusText));',
 '/* «Смотрят больше всего»: те же 2:3, но в три ряда по ширине экрана */': '/* Most watched: same 2:3 cards, in three rows across the '
                                                                            'screen width */',
 '/* Настройки блоков главной: выбор хранится в браузере. */': '/* Dashboard block settings: choice is stored in the browser. */',
 '/* Цветовые темы: миниатюры в настройках, выбор хранится в браузере. */': '/* Color themes: previews in settings, choice is stored in '
                                                                            'the browser. */',
 '/* годовой отчёт */': '/* year in review */',
 '/* календарь-дневник */': '/* activity calendar */',
 '/* на узких экранах меню становится нижней панелью: 5 пунктов, остальное — в шторке «Ещё» */': '/* on narrow screens the menu becomes a '
                                                                                                 'bottom bar: 5 items, the rest in the '
                                                                                                 'More sheet */',
 '/* нижняя шторка «Ещё» на мобильных */': '/* bottom More sheet on mobile */',
 '// У эпизодов бэкдропа обычно нет, но есть Primary — используем его в шапке.': '// Episodes usually have no backdrop, but have a Primary '
                                                                                 'image — use it in the header.',
 '0 мин': '0 min',
 '0м': '0m',
 '30 дней': '30 days',
 '7 дней': '7 days',
 '90 дней': '90 days',
 'Jellyfin ${st.jellyfin_url} · опрос ${st.poll_interval}с': 'Jellyfin ${st.jellyfin_url} · poll ${st.poll_interval}s',
 'Jellyfin · без времени': 'Jellyfin · no time',
 '· ОШИБКА:': '· ERROR:',
 '· транскод ${r.transcode_pct}%': '· transcode ${r.transcode_pct}%',
 'Август': 'August',
 'Автоматических копий ещё нет': 'No automatic backups yet',
 'Автопроверка:': 'Auto check:',
 'Активнее всех': 'Most active',
 'Активные дни': 'Active days',
 'Актёр': 'Actor',
 'Актёры и дубли': 'Actors and duplicates',
 'Апрель': 'April',
 'Балласт: без просмотров дольше, дн.': 'Ballast: no plays for more than, days',
 'Без просмотров больше ${data.stale_days||90} дней': 'No plays for more than ${data.stale_days||90} days',
 'Без сезона': 'No season',
 'В ролях': 'Cast',
 'В этот день просмотров не было': 'No plays on this day',
 'Вернуть в учёт': 'Restore to counting',
 'Версия': 'Version',
 'Влияет на все блоки: порог «досмотрено», окно объединения сессий, минимальную длительность и скрытые библиотеки/зрители/элементы.': 'Affects all '
                                                                                                                             'blocks: '
                                                                                                                             'watched '
                                                                                                                             'threshold, '
                                                                                                                             'session '
                                                                                                                             'merge '
                                                                                                                             'window, '
                                                                                                                             'minimum '
                                                                                                                             'duration and '
                                                                                                                             'hidden '
                                                                                                                             'libraries/viewers/'
                                                                                                                             'items.',
 'Возвращено в учёт': 'Restored',
 'Время известно для ${timed} из ${r.plays} просмотров': 'Time known for ${timed} of ${r.plays} plays',
 'Вс': 'Sun',
 'Все сериалы': 'All series',
 'Все фильмы': 'All movies',
 'Вся история': 'All history',
 'Вт': 'Tue',
 'Выберите основной и хотя бы один дубль': 'Select a primary actor and at least one duplicate',
 'Выбор сохраняется в этом браузере': 'Choice is saved in this browser',
 'Давно не смотрели': 'Long unwatched',
 'Давно не смотрели — больше ${data.stale_days||90} дн. без просмотра · недавно добавленные — за ${data.recent_days||30} дн.': 'Long '
                                                                                                                               'unwatched '
                                                                                                                               '— more '
                                                                                                                               'than '
                                                                                                                               '${data.stale_days||90} '
                                                                                                                               'days '
                                                                                                                               'without '
                                                                                                                               'plays · '
                                                                                                                               'recently '
                                                                                                                               'added — '
                                                                                                                               'within '
                                                                                                                               '${data.recent_days||30} '
                                                                                                                               'days',
 'Дата': 'Date',
 'Декабрь': 'December',
 'Добавлены за последние ${data.recent_days||30} дней': 'Added in the last ${data.recent_days||30} days',
 'Досмотрено, %': 'Watched, %',
 'Доступно обновление': 'Update available',
 'Дубли не найдены': 'No duplicates found',
 'Есть 4K-версия того же тайтла. Обычную версию можно удалить вручную, если качества 4K достаточно.': 'There is a 4K version of the same '
                                                                                                      'title. You can remove the regular '
                                                                                                      'version manually if 4K quality is '
                                                                                                      'enough.',
 'Есть в истории, но удалены из Jellyfin': 'In history but removed from Jellyfin',
 'Ещё ${rows.length-top} →': 'More ${rows.length-top} →',
 'Ещё не проверялось': 'Not checked yet',
 'Жанр': 'Genre',
 'Жанр: ${genre}': 'Genre: ${genre}',
 'Занято ${esc(pct)}% из ${fmtBytes(v.total)}': 'Used ${esc(pct)}% of ${fmtBytes(v.total)}',
 'Зрители': 'Viewers',
 'Имя сервера': 'Server name',
 'Исключено из учёта': 'Excluded from counting',
 'Исключить библиотеки': 'Exclude libraries',
 'Исключить пользователей': 'Exclude users',
 'Исключённые элементы': 'Excluded items',
 'Пока ничего не исключено': 'Nothing excluded yet',
 'Вернуть': 'Restore',
 'Просмотры не учитываются в статистике': 'Plays are not counted in statistics',
 'ИСКЛЮЧЁН': 'EXCLUDED',
 'Учитывать в статистике': 'Include in statistics',
 'Не учитывать в статистике': 'Exclude from statistics',
 'Исключён из статистики': 'Excluded from statistics',
 'Источник': 'Source',
 'Июль': 'July',
 'Июнь': 'June',
 'Как': 'How',
 'Как часто обновлять медиатеку, «Хранителя» и историю из Jellyfin. Изменение применяется без перезапуска.': 'How often to update the '
                                                                                                             'library, Keeper and history '
                                                                                                             'from Jellyfin. Change '
                                                                                                             'applies without restart.',
 'Календарь активности': 'Activity calendar',
 'Календарь-дневник': 'Calendar',
 'Кандидатов': 'Candidates',
 'Карточка «Пользователи»': 'Users card',
 'Карточка «Транскод»': 'Transcode card',
 'Копий пока нет': 'No backups yet',
 'Копия не создана:': 'Backup not created:',
 'Кто': 'Who',
 'Кто смотрел': 'Who watched',
 'Листать влево': 'Scroll left',
 'Листать вправо': 'Scroll right',
 'Лучший день: ${best.label} · ${best.plays} просмотров': 'Best day: ${best.label} · ${best.plays} plays',
 'Любимые актёры': 'Favorite actors',
 'Любимый день недели': 'Favorite weekday',
 'Любимый жанр': 'Favorite genre',
 'Любой размер': 'Any size',
 'Май': 'May',
 'Март': 'March',
 'Месяц': 'Month',
 'Минимальный просмотр, сек': 'Minimum play, sec',
 'Минимальный размер': 'Minimum size',
 'Можно освободить': 'Can free up',
 'Мята': 'Mint',
 'Не смотрел': 'Not watched',
 'Не удалось загрузить': 'Failed to load',
 'Не удалось загрузить настройки копий': 'Failed to load backup settings',
 'Не удалось изменить:': 'Failed to update:',
 'Не удалось объединить:': 'Failed to merge:',
 'Не удалось разделить:': 'Failed to split:',
 'Не удалось удалить:': 'Failed to delete:',
 'Не учитываются': 'Not counted',
 'Недавно добавленные': 'Recently added',
 'Неделя с': 'Week of',
 'Нет вариантов': 'No options',
 'Нет сессий': 'No sessions',
 'Никто ещё не смотрел': 'No one has watched yet',
 'Никто не смотрел дольше порога. Решение за вами: оставить тайтл или удалить файл вручную в Jellyfin. Хранитель ничего не удаляет.': 'No '
                                                                                                                                      'one '
                                                                                                                                      'has '
                                                                                                                                      'watched '
                                                                                                                                      'this '
                                                                                                                                      'for '
                                                                                                                                      'longer '
                                                                                                                                      'than '
                                                                                                                                      'the '
                                                                                                                                      'threshold. '
                                                                                                                                      'It '
                                                                                                                                      'is '
                                                                                                                                      'your '
                                                                                                                                      'decision: '
                                                                                                                                      'keep '
                                                                                                                                      'the '
                                                                                                                                      'title '
                                                                                                                                      'or '
                                                                                                                                      'delete '
                                                                                                                                      'the '
                                                                                                                                      'file '
                                                                                                                                      'manually '
                                                                                                                                      'in '
                                                                                                                                      'Jellyfin. '
                                                                                                                                      'Keeper '
                                                                                                                                      'never '
                                                                                                                                      'deletes '
                                                                                                                                      'anything.',
 'Ничего не играет — потоки появятся здесь автоматически': 'Nothing is playing — streams will appear here automatically',
 'Ноябрь': 'November',
 'Объединено': 'Merged',
 'Объединено из отрезков': 'Merged from segments',
 'Объединить': 'Merge',
 'Объединённые пары': 'Merged pairs',
 'Объём медиатеки': 'Library size',
 'Один зритель: не смотрел дольше, дн.': 'One viewer: unwatched for longer than, days',
 'Океан': 'Ocean',
 'Окно продолжения, мин': 'Merge window, min',
 'Октябрь': 'October',
 'Операционная система': 'Operating system',
 'Опрос': 'Poll',
 'Открыть в Jellyfin ↗': 'Open in Jellyfin ↗',
 'Ошибка дня:': 'Day error:',
 'Ошибка загрузки': 'Load error',
 'Ошибка календаря: ${esc(e.message)}': 'Calendar error: ${esc(e.message)}',
 'Память': 'Memory',
 'Период': 'Period',
 'Периодичность проверки': 'Scan interval',
 'Периодичность резервных копий': 'Backup interval',
 'Периодичность сохранена': 'Interval saved',
 'Периодичность, мин': 'Interval, min',
 'Плагин': 'Plugin',
 'Пн': 'Mon',
 'По году': 'By year',
 'По длительности': 'By duration',
 'По зрителям': 'By viewers',
 'По числу зрителей': 'By viewer count',
 'Поиск по кандидатам': 'Search candidates',
 'Поиск по медиатеке': 'Search library',
 'Поиск по названию или причине…': 'Search by title or reason…',
 'Поиск по названию…': 'Search by title…',
 'Показать в медиатеке': 'Show in library',
 'Показать ещё ${all.length-20}': 'Show more ${all.length-20}',
 'Показать ещё ${hidden}': 'Show more ${hidden}',
 'Пороги и исключения': 'Thresholds and exclusions',
 'Последняя: ${clock(d.last_backup)}': 'Last: ${clock(d.last_backup)}',
 'Предыдущий месяц': 'Previous month',
 'Приложения': 'Apps',
 'Проверено: ${clock(d.scanned_at)}': 'Checked: ${clock(d.scanned_at)}',
 'Проверить сейчас': 'Check now',
 'Проверка завершена': 'Check complete',
 'Проверяем…': 'Checking…',
 'Прогресс просмотра ${pctText}': 'Playback progress ${pctText}',
 'Продолжительность: ${esc(dur(it.run_seconds))}': 'Duration: ${esc(dur(it.run_seconds))}',
 'Просмотр не завершён': 'Play not finished',
 'Просмотрено ${pctText} · осталось ${dur(remaining)}': 'Watched ${pctText} · ${dur(remaining)} left',
 'Просмотров в месяц': 'Plays per month',
 'Просмотров нет': 'No plays',
 'Прямой поток ${Math.round(100-p)}%': 'Direct stream ${Math.round(100-p)}%',
 'Пт': 'Fri',
 'Работает': 'Running',
 'Разделено': 'Split',
 'Разделить': 'Split',
 'Разделы медиатеки': 'Library sections',
 'Размер': 'Size',
 'Резервные копии': 'Backups',
 'Сб': 'Sat',
 'Сегодня': 'Today',
 'Сезон ${esc(sn)}': 'Season ${esc(sn)}',
 'Сезоны и серии': 'Seasons and episodes',
 'Сейчас': 'Now',
 'Сентябрь': 'September',
 'Сервис JellyWatchers': 'JellyWatchers service',
 'Сервис Jellyfin': 'Jellyfin service',
 'Сериалы считаются один раз; эпизоды — как просмотры.': 'Series are counted once; episodes count as plays.',
 'Сериалы →': 'Series →',
 'Серий нет': 'No episodes',
 'Серия': 'Episode',
 'Сессий нет': 'No sessions',
 'Синхронизация': 'Sync',
 'Следующий месяц': 'Next month',
 'Смотрел': 'Watched',
 'Смотрел только один': 'Watched by one only',
 'Смотрел только один человек и давно. Проверьте, нужен ли тайтл этому зрителю, прежде чем удалять.': 'Only one person watched it and long '
                                                                                                      'ago. Check whether this viewer '
                                                                                                      'still needs the title before '
                                                                                                      'deleting.',
 'Смотрели': 'Watched',
 'Сначала крупные': 'Largest first',
 'Сначала новые': 'Newest first',
 'Совпадение по имени': 'Name match',
 'Создаю копию…': 'Creating backup…',
 'Состояние': 'Status',
 'Сохранено: каждые ${r.sync_interval_minutes} мин': 'Saved: every ${r.sync_interval_minutes} min',
 'Ср': 'Wed',
 'Средняя': 'Average',
 'Статистика с ${fmtDate(String(st.service_started_at).slice(0,10))}': 'Statistics since '
                                                                       '${fmtDate(String(st.service_started_at).slice(0,10))}',
 'Тайтлы с этим актёром': 'Titles with this actor',
 'Тайтлы: ${name||': 'Titles: ${name||',
 'Роль: ': 'Role: ',
 'Тема оформления': 'Theme',
 'Топ сериалов': 'Top series',
 'Топ фильмов': 'Top movies',
 'Транскод': 'Transcode',
 'Транскодирование ${p}%': 'Transcoding ${p}%',
 'Требуется перезапуск': 'Restart required',
 'Уверенность совпадения: ${score===null?': 'Match confidence: ${score===null?',
 'Удалить копию': 'Delete backup',
 'Удалить резервную копию ${file}?': 'Delete backup ${file}?',
 'Удалённые': 'Deleted',
 'Устройства': 'Devices',
 'Учитывать 4K-дубли': 'Include 4K duplicates',
 'Файл': 'File',
 'Февраль': 'February',
 'Фильмы и сериалы': 'Movies and series',
 'Фильмы →': 'Movies →',
 'Хост': 'Host',
 'Хранилище': 'Storage',
 'Хранитель': 'Keeper',
 'Хранитель ничего не удаляет — только показывает кандидатов. Балласт: без просмотров дольше ${s.ballast_days??180} дн. · один зритель: дольше ${s.one_watcher_days??180} дн. · 4K-дубли ${s.include_4k_duplicates?': 'Keeper '
                                                                                                                                                                                                                      'never '
                                                                                                                                                                                                                      'deletes '
                                                                                                                                                                                                                      'anything '
                                                                                                                                                                                                                      '— '
                                                                                                                                                                                                                      'it '
                                                                                                                                                                                                                      'only '
                                                                                                                                                                                                                      'shows '
                                                                                                                                                                                                                      'candidates. '
                                                                                                                                                                                                                      'Ballast: '
                                                                                                                                                                                                                      'no '
                                                                                                                                                                                                                      'plays '
                                                                                                                                                                                                                      'for '
                                                                                                                                                                                                                      'more '
                                                                                                                                                                                                                      'than '
                                                                                                                                                                                                                      '${s.ballast_days??180} '
                                                                                                                                                                                                                      'days '
                                                                                                                                                                                                                      '· '
                                                                                                                                                                                                                      'one '
                                                                                                                                                                                                                      'viewer: '
                                                                                                                                                                                                                      'longer '
                                                                                                                                                                                                                      'than '
                                                                                                                                                                                                                      '${s.one_watcher_days??180} '
                                                                                                                                                                                                                      'days '
                                                                                                                                                                                                                      '· '
                                                                                                                                                                                                                      '4K '
                                                                                                                                                                                                                      'duplicates '
                                                                                                                                                                                                                      '${s.include_4k_duplicates?',
 'Чт': 'Thu',
 'Что смотрел': 'Watched',
 'Элемент удалён из медиатеки': 'Item removed from library',
 'Элемент удалён из медиатеки Jellyfin': 'Item removed from Jellyfin library',
 'Элемент удалён из медиатеки Jellyfin — остались только метаданные и история.': 'Item removed from Jellyfin library — only metadata and '
                                                                                 'history remain.',
 'Эти персоны скрыты из топа и из поиска дублей — например, когда в одном тайтле русское и английское имя записаны отдельными персонами.': 'These '
                                                                                                                                           'people '
                                                                                                                                           'are '
                                                                                                                                           'hidden '
                                                                                                                                           'from '
                                                                                                                                           'the '
                                                                                                                                           'top '
                                                                                                                                           'and '
                                                                                                                                           'duplicate '
                                                                                                                                           'search '
                                                                                                                                           '— '
                                                                                                                                           'for '
                                                                                                                                           'example '
                                                                                                                                           'when '
                                                                                                                                           'Russian '
                                                                                                                                           'and '
                                                                                                                                           'English '
                                                                                                                                           'names '
                                                                                                                                           'of '
                                                                                                                                           'the '
                                                                                                                                           'same '
                                                                                                                                           'person '
                                                                                                                                           'are '
                                                                                                                                           'stored '
                                                                                                                                           'as '
                                                                                                                                           'separate '
                                                                                                                                           'people.',
 'Январь': 'January',
 'Янтарь': 'Amber',
 'авг': 'aug',
 'августа': 'August',
 'активность пользователей': 'user activity',
 'апр': 'apr',
 'апреля': 'April',
 'без пробелов и проверок': 'without gaps or checks',
 'библиотека': 'library',
 'в реальном времени': 'in real time',
 'включены': 'on',
 'время${timeNote}': 'time${timeNote}',
 'год': 'year',
 'дек': 'dec',
 'декабря': 'December',
 'длительность': 'duration',
 'доступно ${fmtBytes(mem.available)}': 'available ${fmtBytes(mem.available)}',
 'есть начатые': 'has started',
 'загрузка…': 'loading…',
 'занято и свободно': 'used and free',
 'из': 'of',
 'итоги года': 'year in review',
 'июл': 'jul',
 'июля': 'July',
 'июн': 'jun',
 'июня': 'June',
 'каждые 14 дней': 'every 14 days',
 'каждые 30 дней': 'every 30 days',
 'каждые 7 дней': 'every 7 days',
 'как смотрели': 'how they watched',
 'локальный': 'local',
 'май': 'may',
 'макс. ${longest}': 'max. ${longest}',
 'мар': 'mar',
 'марта': 'March',
 'мая': 'May',
 'медиастатистика': 'media statistics',
 'начато': 'started',
 'не смотрели': 'not watched',
 'не учитывать': 'do not count',
 'недосмотрено': 'unfinished',
 'нет данных': 'no data',
 'ноя': 'nov',
 'ноября': 'November',
 'обновлено ${clock(host.collected_at)}': 'updated ${clock(host.collected_at)}',
 'окт': 'oct',
 'октября': 'October',
 'оставить основным': 'keep primary',
 'от 1 ГБ': 'from 1 GB',
 'от 10 ГБ': 'from 10 GB',
 'от 20 ГБ': 'from 20 GB',
 'от 5 ГБ': 'from 5 GB',
 'папки на дисках': 'folders on disks',
 'по количеству просмотров': 'by play count',
 'по числу тайтлов': 'by title count',
 'последний просмотр ${clock(r.last_played)}': 'last played ${clock(r.last_played)}',
 'постеры и часы': 'posters and hours',
 'просмотрено': 'watched',
 'просмотры по дням недели': 'plays by weekday',
 'раз в 3 дня': 'every 3 days',
 'раз в неделю': 'weekly',
 'раз в сутки': 'daily',
 'раз в час': 'hourly',
 'с ${day(r.day)}': 'from ${day(r.day)}',
 'с учётом фильтров': 'with filters applied',
 'сделать сейчас': 'run now',
 'сен': 'sep',
 'сентября': 'September',
 'сервер и сервис': 'server and service',
 'сервис статистики': 'statistics service',
 'серий': 'episodes',
 'серий пока нет': 'no episodes yet',
 'сеть': 'network',
 'скачать последнюю копию': 'download latest backup',
 'ср. ${esc(summary.average_per_active_day||0)} за активный день': 'avg. ${esc(summary.average_per_active_day||0)} per active day',
 'топ 20 · по числу тайтлов': 'top 20 · by title count',
 'удалена': 'deleted',
 'учтено ${Number(s.timed_plays)||0} из ${s.plays}': 'counted ${Number(s.timed_plays)||0} of ${s.plays}',
 'учтено ${d.timed_plays} из ${d.plays}': 'counted ${d.timed_plays} of ${d.plays}',
 'фев': 'feb',
 'февраля': 'February',
 'фильмы и сериалы в каталоге': 'movies and series in catalog',
 'часы и просмотры по разделам': 'hours and plays by section',
 'часы просмотра': 'watch hours',
 'чем и с чего смотрели': 'what they watched and on what',
 'что и когда смотрели': 'what and when they watched',
 'эпизоды и сезоны суммируются по сериалу': 'episodes and seasons are summed by series',
 'янв': 'jan',
 'января': 'January',
 '⏸ Пауза': '⏸ Paused',
 '▶ Играет': '▶ Playing',
 '⚙ Настройки страницы': '⚙ Page settings',
 '⚠ Найдены дубли актёров: ${n} · открыть список': '⚠ Actor duplicates found: ${n} · open list',
 'Язык интерфейса': 'Interface language',
 'Язык': 'Language',
 'Авто': 'Auto',
 'Русский': 'Russian',
 'Хранилище:': 'Storage:',
 'Балласт': 'Ballast',
 'Один зритель, давно': 'One watcher, long ago',
 '4K-дубли': '4K duplicates',
 'Никто не смотрел · добавлен ${p.age} дн. назад': 'No one watched · added ${p.age} days ago',
 'Смотрел только ${p.who} · ${p.idle} дн. назад': 'Watched only by ${p.who} · ${p.idle} days ago',
 "Есть 4K-версия: ${p.names||''}": "Have 4K version: ${p.names||''}",
 'Первичная настройка': 'Initial setup',
 'Код': 'Code',
 'Доступ': 'Access',
 'Вход': 'Sign in',
 'Готово': 'Done',
 'Загрузка…': 'Loading…',
 'Подтвердите код настройки': 'Confirm the setup code',
 'Код напечатан в терминале при запуске сервиса. Он нужен, чтобы мастер не мог открыть посторонний в локальной сети.': 'The code was '
                                                                                                                       'printed in the '
                                                                                                                       'terminal when the '
                                                                                                                       'service started. '
                                                                                                                       'It prevents '
                                                                                                                       'strangers on the '
                                                                                                                       'local network from '
                                                                                                                       'opening the '
                                                                                                                       'wizard.',
 'Код подтверждён.': 'Code confirmed.',
 'Далее': 'Next',
 'Одноразовый код': 'One-time code',
 'Если код утерян, на сервере выполните: python3 run.py --regenerate-setup-code': 'If the code is lost, run on the server: python3 run.py '
                                                                                  '--regenerate-setup-code',
 'Проверить код': 'Verify code',
 'Подключение к Jellyfin': 'Connect to Jellyfin',
 'Сервис читает статистику и медиатеку через Jellyfin API и ничего не меняет в вашей библиотеке.': 'The service reads statistics and the '
                                                                                                   'library through the Jellyfin API and '
                                                                                                   'never changes your library.',
 'Адрес Jellyfin': 'Jellyfin URL',
 'Способ доступа к Jellyfin': 'Jellyfin access method',
 'API-ключ': 'API key',
 'Логин и пароль администратора': 'Administrator username and password',
 'API-ключ Jellyfin': 'Jellyfin API key',
 'Ключ из панели Jellyfin': 'Key from the Jellyfin dashboard',
 'Панель управления Jellyfin → API-ключи → создать ключ для JellyWatchers.': 'Jellyfin Dashboard → API Keys → create a key for '
                                                                             'JellyWatchers.',
 'Логин администратора Jellyfin': 'Jellyfin administrator username',
 'Пароль администратора Jellyfin': 'Jellyfin administrator password',
 'По логину и паролю сервис получит API-токен и сохранит его в защищённом конфиге.': 'The service will use the username and password to '
                                                                                     'get an API token and store it in a protected config.',
 'Публичный адрес Jellyfin (необязательно)': 'Public Jellyfin URL (optional)',
 'Нужен для ссылок «Открыть в Jellyfin», если сервис обращается к Jellyfin по 127.0.0.1, а дашборд открыт с других устройств.': 'Used for '
                                                                                                                                '“Open in '
                                                                                                                                'Jellyfin” '
                                                                                                                                'links '
                                                                                                                                'when the '
                                                                                                                                'service '
                                                                                                                                'connects '
                                                                                                                                'to '
                                                                                                                                'Jellyfin '
                                                                                                                                'via '
                                                                                                                                '127.0.0.1 '
                                                                                                                                'but the '
                                                                                                                                'dashboard '
                                                                                                                                'is opened '
                                                                                                                                'from '
                                                                                                                                'other '
                                                                                                                                'devices.',
 'Проверить подключение': 'Test connection',
 'Назад': 'Back',
 'Доступ к дашборду': 'Dashboard access',
 'Выберите, где будет открываться дашборд. Адрес и порт применятся после завершения мастера — сервис перезапустится автоматически.': 'Choose '
                                                                                                                                     'where '
                                                                                                                                     'the '
                                                                                                                                     'dashboard '
                                                                                                                                     'will '
                                                                                                                                     'be '
                                                                                                                                     'available. '
                                                                                                                                     'The '
                                                                                                                                     'address '
                                                                                                                                     'and '
                                                                                                                                     'port '
                                                                                                                                     'take '
                                                                                                                                     'effect '
                                                                                                                                     'after '
                                                                                                                                     'the '
                                                                                                                                     'wizard '
                                                                                                                                     'finishes '
                                                                                                                                     '— '
                                                                                                                                     'the '
                                                                                                                                     'service '
                                                                                                                                     'restarts '
                                                                                                                                     'automatically.',
 'Слушать адрес': 'Listen address',
 'Только этот компьютер (127.0.0.1)': 'This computer only (127.0.0.1)',
 'Безопасный вариант для reverse proxy или SSH-туннеля: снаружи порт недоступен.': 'The safe option for a reverse proxy or SSH tunnel: the '
                                                                                   'port is not exposed externally.',
 'Вся локальная сеть (0.0.0.0)': 'The whole local network (0.0.0.0)',
 'Дашборд будет доступен с других устройств в сети. Включите вход по паролю на следующем шаге.': 'The dashboard will be available from '
                                                                                                 'other devices on the network. Enable '
                                                                                                 'password sign-in in the next step.',
 'Порт': 'Port',
 'Вход в дашборд': 'Dashboard sign-in',
 'Логин и пароль защищают дашборд от посторонних. Пароль хранится только в виде хеша.': 'A username and password protect the dashboard '
                                                                                        'from strangers. The password is stored only as a '
                                                                                        'hash.',
 'Включить вход по логину и паролю': 'Enable username and password sign-in',
 'Логин': 'Username',
 'Пароль': 'Password',
 'Не короче 6 символов': 'At least 6 characters',
 'Повторите пароль': 'Repeat password',
 'Дашборд будет доступен всей локальной сети без пароля. Включать так не рекомендуется.': 'The dashboard will be available to the whole '
                                                                                          'local network without a password. This is not '
                                                                                          'recommended.',
 'Дополнительно': 'Advanced',
 'Синхронизация с Jellyfin, мин': 'Jellyfin sync, min',
 'Искать постеры актёров вне Jellyfin (TMDb, TVDB, Wikidata)': 'Look up actor posters outside Jellyfin (TMDb, TVDB, Wikidata)',
 'Ключи внешних источников (необязательно)': 'External source keys (optional)',
 'API-ключ TMDb': 'TMDb API key',
 'API-ключ TVDB': 'TVDB API key',
 'PIN TVDB': 'TVDB PIN',
 'После завершения сервис запустит первую синхронизацию медиатеки и истории. Это может занять до минуты.': 'After finishing, the service '
                                                                                                           'starts the first library and '
                                                                                                           'history sync. This may take up '
                                                                                                           'to a minute.',
 'Завершить настройку': 'Finish setup',
 'Настройка сохранена': 'Setup saved',
 'Сервис перезапускается и запускает первую синхронизацию.': 'The service is restarting and starting the first sync.',
 'Ожидаем запуск сервиса…': 'Waiting for the service to start…',
 'JellyWatchersServer · локальная статистика Jellyfin': 'JellyWatchersServer · local Jellyfin statistics',
 'JellyWatchersServer — первичная настройка': 'JellyWatchersServer — initial setup',
 'Не удалось загрузить состояние настройки. Обновите страницу.': 'Could not load setup state. Refresh the page.',
 'Введите одноразовый код': 'Enter the one-time code',
 'Проверяем подключение…': 'Testing connection…',
 'Подключение работает': 'Connection works',
 'Укажите адрес Jellyfin': 'Enter the Jellyfin URL',
 'Укажите API-ключ Jellyfin': 'Enter the Jellyfin API key',
 'Укажите логин и пароль администратора Jellyfin': 'Enter the Jellyfin administrator username and password',
 'Укажите логин для входа': 'Enter a sign-in username',
 'Пароль должен быть не короче 6 символов': 'Password must be at least 6 characters',
 'Пароли не совпадают': 'Passwords do not match',
 'Сохраняем настройки…': 'Saving settings…',
 'Сервис запускается дольше обычного. Проверьте журнал сервиса.': 'The service is taking longer than usual to start. Check the service '
                                                                  'log.',
 'Если страница не открылась, перейдите вручную:': 'If the page did not open, go there manually:',
 'Ключ уже сохранён — оставьте поле пустым, чтобы не менять.': 'The key is already saved — leave the field blank to keep it.',
 'JellyWatchersServer — вход': 'JellyWatchersServer — sign in',
 'статистика Jellyfin': 'Jellyfin statistics',
 'Вход в JellyWatchersServer': 'Sign in to JellyWatchersServer',
 'Введите логин и пароль, заданные при настройке сервиса.': 'Enter the username and password set during service setup.',
 'Войти': 'Sign in',
 'Входим…': 'Signing in…',
 'Введите логин и пароль': 'Enter username and password',
 'Неверный логин или пароль': 'Invalid username or password',
 'Аккаунт дашборда': 'Dashboard account',
 'Вы вошли как': 'Signed in as',
 'Текущий пароль': 'Current password',
 'Новый пароль': 'New password',
 'Сменить пароль': 'Change password',
 'Выйти': 'Sign out',
 'Введите текущий пароль': 'Enter the current password',
 'Пароль изменён. Войдите заново…': 'Password changed. Sign in again…',
 'Выходим…': 'Signing out…',
 'Тайтлы': 'Titles',
 'Не найден в тайтлах медиатеки': 'Not found in library titles',
 'Кэш изображений': 'Image cache',
 'Постеры, бэкдропы и аватары перепроверяются в Jellyfin по истечении срока и обновляются, если картинка изменилась.': 'Posters, backdrops and avatars are rechecked in Jellyfin after their expiry and refreshed if the image has changed.',
 'Перепроверять раз в, дней': 'Recheck every, days',
 'Обновить кэш изображений': 'Refresh image cache',
 'Обновить постер': 'Refresh poster',
 'Очистить кэш изображений и загрузить постеры заново?': 'Clear the image cache and load posters again?',
 'Укажите число дней от 1 до 365': 'Enter a number of days from 1 to 365',
 'Обновляю…': 'Refreshing…',
 'Кэш изображений обновлён': 'Image cache refreshed',
 'Не удалось:': 'Failed:',
 'Не удалось обновить постер:': 'Could not refresh the poster:',
 'завершено': 'completed',
 'последняя активность': 'last activity',
 'Доля завершённых тайтлов': 'Share of completed titles',
 '${dcDone} из ${dcTotal}': '${dcDone} of ${dcTotal}',
 'Вкусы': 'Tastes',
 'любимые жанры и десятилетия': 'favorite genres and decades',
 'Любимые жанры': 'Favorite genres',
 'Любимые десятилетия': 'Favorite decades',
 '${y}-е': '${y}s',
}
