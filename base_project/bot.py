  1 import sqlite3
  2 import logging
  3 from datetime import datetime, timedelta
  4 from PIL import Image, ImageDraw, ImageFont
  5 import io
  6 from telegram import Update
  7 from telegram.ext import Application, CommandHandler, CallbackContext, MessageHandler, filters
  8 
  9 # Настройка логирования
 10 logging.basicConfig(
 11     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
 12     level=logging.INFO
 13 )
 14 
 15 # ⚠️ ЗАМЕНИТЕ ЭТИ ДВЕ СТРОКИ НА СВОИ ДАННЫЕ!
 16 BOT_TOKEN = "8000079628:AAHle5Q39ZwlCSIMA7mP7j2AbJ7vfxrwf5E"
 17 YOUR_USER_ID = 7892045071  # ВАШ_ID_ЗДЕСЬ
 18 
 19 conn = sqlite3.connect('scammers.db', check_same_thread=False)
 20 cursor = conn.cursor()
 21 
 22 def init_db():
 23     cursor.execute('''
 24         CREATE TABLE IF NOT EXISTS scammers (
 25             id INTEGER PRIMARY KEY AUTOINCREMENT,
 26             user_id INTEGER UNIQUE NOT NULL,
 27             username TEXT,
 28             proof TEXT NOT NULL,
 29             added_by INTEGER NOT NULL,
 30             added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 31             scam_type TEXT
 32         )
 33     ''')
 34     cursor.execute('''
 35         CREATE TABLE IF NOT EXISTS admins (
 36             admin_id INTEGER PRIMARY KEY,
 37             username TEXT,
 38             role TEXT NOT NULL DEFAULT 'admin'
 39         )
 40     ''')
 41     cursor.execute('''
 42         CREATE TABLE IF NOT EXISTS bans (
 43             id INTEGER PRIMARY KEY AUTOINCREMENT,
 44             user_id INTEGER NOT NULL,
 45             username TEXT,
 46             reason TEXT NOT NULL,
 47             banned_by INTEGER NOT NULL,
 48             ban_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 49             chat_id INTEGER
 50         )
 51     ''')
 52     cursor.execute('''
 53         CREATE TABLE IF NOT EXISTS warns (
 54             id INTEGER PRIMARY KEY AUTOINCREMENT,
 55             user_id INTEGER NOT NULL,
 56             username TEXT,
 57             reason TEXT NOT NULL,
 58             warned_by INTEGER NOT NULL,
 59             warn_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 60             chat_id INTEGER
 61         )
 62     ''')
 63     cursor.execute('''
 64         CREATE TABLE IF NOT EXISTS mutes (
 65             id INTEGER PRIMARY KEY AUTOINCREMENT,
 66             user_id INTEGER NOT NULL,
 67             username TEXT,
 68             reason TEXT NOT NULL,
 69             muted_by INTEGER NOT NULL,
 70             mute_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 71             unmute_date TIMESTAMP,
 72             chat_id INTEGER
 73         )
 74     ''')
 75     cursor.execute("INSERT OR IGNORE INTO admins (admin_id, role) VALUES (?, 'owner')", (YOUR_USER_ID,))
 76     conn.commit()
 77 
 78 def is_owner(user_id):
 79     cursor.execute("SELECT 1 FROM admins WHERE admin_id = ? AND role = 'owner'", (user_id,))
 80     return cursor.fetchone() is not None
 81 
 82 def is_admin(user_id):
 83     cursor.execute("SELECT 1 FROM admins WHERE admin_id = ?", (user_id,))
 84     return cursor.fetchone() is not None
 85 
 86 def get_user_role(user_id):
 87     cursor.execute("SELECT role FROM admins WHERE admin_id = ?", (user_id,))
 88     result = cursor.fetchone()
 89     return result[0] if result else 'user'
 90 
 91 def is_target_owner(target_username):
 92     cursor.execute("SELECT 1 FROM admins WHERE username = ? AND role = 'owner'", (target_username,))
 93     return cursor.fetchone() is not None
 94 
 95 def create_status_image(status, user_info=""):
 96     colors = {
 97         'скамер': ('#FF0000', '#FFFFFF'),
 98         'владелец': ('#FFD700', '#000000'),
 99         'администратор': ('#4169E1', '#FFFFFF'),
100         'обычный пользователь': ('#00FF00', '#000000')
101     }
102     
103     bg_color, text_color = colors.get(status, ('#808080', '#FFFFFF'))
104     
105     width, height = 600, 300
106     image = Image.new('RGB', (width, height), color=bg_color)
107     draw = ImageDraw.Draw(image)
108     
109     # Рамка
110     draw.rectangle([0, 0, width-1, height-1], outline='#000000', width=5)
111     
112     # Шрифт
113     font = ImageFont.load_default()
114     
115     # Основной текст
116     status_text = status.upper()
117     text_width = len(status_text) * 20
118     text_height = 30
119     
120     x = (width - text_width) // 2
121     y = (height - text_height) // 2
122     
123     draw.text((x, y), status_text, fill=text_color, font=font)
124     
125     # Дополнительная информация
126     if user_info:
127         draw.text((50, y + 50), user_info, fill=text_color, font=font)
128     
129     img_byte_arr = io.BytesIO()
130     image.save(img_byte_arr, format='PNG')
131     img_byte_arr.seek(0)
132     
133     return img_byte_arr
134 
135 def only_in_chats(func):
136     async def wrapper(update: Update, context: CallbackContext):
137         if update.effective_chat.type == 'private':
138             await update.message.reply_text(
139                 "❌ Этот бот работает только в чатах и группах!\n\n"
140                 "Добавьте бота в ваш чат и используйте команды там."
141             )
142             return
143         return await func(update, context)
144     return wrapper
145 
146 @only_in_chats
147 async def start(update: Update, context: CallbackContext):
148     user_id = update.effective_user.id
149     username = update.effective_user.username
150     full_name = update.effective_user.full_name
151     chat_title = update.effective_chat.title
152     
153     if is_admin(user_id) and username:
154         cursor.execute("UPDATE admins SET username = ? WHERE admin_id = ?", (username, user_id))
155         conn.commit()
156     
157     role = get_user_role(user_id)
158     role_text = "👑 Владелец" if role == 'owner' else "👮 Администратор" if role == 'admin' else "👤 Пользователь"
159     
160     text = (
161         f"🛡️ База данных скамеров активирована в чате \"{chat_title}\"!\n\n"
162         f"👤 Ваш статус: {role_text}\n\n"
163         "📝 Основные команды:\n"
164         "• /check @username - Проверить пользователя\n"
165         "• /check 123456789 - Проверить по ID\n"
166         "• /stats - Статистика базы\n"
167         "• /help - Справка по командам\n"
168     )
169     
170     if is_admin(user_id):
171         text += "\n👮 Команды модерации:\n"
172         text += "• /ban @username причина - Забанить пользователя\n"
173         text += "• /unban @username - Разбанить пользователя\n"
174         text += "• /warn @username причина - Выдать варн\n"
175         text += "• /mute @username время причина - Замутить\n"
176         text += "• /unmute @username - Размутить\n"
177         text += "• /warns @username - Посмотреть варны\n"
178         text += "• /banlist - Список банов\n"
179         text += "• /add_scammer user_id|пруфы|тип - Добавить скамера\n"
180     
181     if is_owner(user_id):
182         text += "\n👑 Команды владельца:\n"
183         text += "• /add_admin @username - Добавить администратора\n"
184         text += "• /add_owner @username - Добавить владельца\n"
185         text += "• /list_admins - Список администраторов\n"
186     
187     await update.message.reply_text(text)
188 
189 @only_in_chats
190 async def help_command(update: Update, context: CallbackContext):
191     user_id = update.effective_user.id
192     
193     text = (
194         "📖 Справка по командам базы скамеров:\n\n"
195         "👤 Основные команды:\n"
196         "• /start - Запустить бота\n"
197         "• /check @username - Проверить пользователя\n"
198         "• /check 123456789 - Проверить по ID\n"
199         "• /stats - Статистика базы\n"
200         "• /help - Эта справка\n\n"
201     )
202     
203     if is_admin(user_id):
204         text += (
205             "👮 Команды модерации:\n"
206             "• /ban @username причина - Бан пользователя\n"
207             "• /unban @username - Разбан пользователя\n"
208             "• /warn @username причина - Выдать варн\n"
209             "• /mute @username время причина - Мут\n"
210             "• /unmute @username - Размутить\n"
211             "• /warns @username - Варны пользователя\n"
212             "• /banlist - Список банов\n"
213             "• /add_scammer user_id|пруфы|тип - Добавить скамера\n\n"
214             "⚠️ Невозможно выдать санкции владельцу!\n\n"
215             "Примеры:\n"
216             "/ban @username Спам\n"
217             "/warn @username Оскорбления\n"
218             "/mute @username 1h Флуд\n"
219             "/mute @username 30m Реклама\n"
220         )
221     
222     if is_owner(user_id):
223         text += (
224             "👑 Команды владельца:\n"
225             "• /add_admin @username - Добавить администратора\n"
226             "• /add_owner @username - Добавить владельца\n"
227             "• /list_admins - Список администраторов\n"
228         )
229     
230     await update.message.reply_text(text)
231 
232 @only_in_chats
233 async def check_user(update: Update, context: CallbackContext):
234     if not context.args:
235         await update.message.reply_text("❌ Использование: /check @username или /check 123456789")
236         return
237     
238     search_query = context.args[0]
239 
240     # Сначала проверяем базу скамеров
241     if search_query.isdigit():
242         cursor.execute("SELECT user_id, username, proof, scam_type FROM scammers WHERE user_id = ?", (int(search_query),))
243         scammer_data = cursor.fetchone()
244         
245         if scammer_data:
246             user_id, username, proof, scam_type = scammer_data
247             user_info = f"ID: {user_id}" + (f" | @{username}" if username else "")
248             image_bytes = create_status_image('скамер', user_info)
249             
250             text = f"🚨 НАЙДЕН В БАЗЕ СКАМЕРОВ!\n\n👤 ID: `{user_id}`\n"
251             if username:
252                 text += f"📱 Username: @{username}\n"
253             if scam_type:
254                 text += f"🎯 Тип скама: {scam_type}\n"
255             text += f"📝 Пруфы: {proof}"
256             
257             await update.message.reply_photo(
258                 photo=image_bytes,
259                 caption=text,
260                 parse_mode='Markdown'
261             )
262             return
263 
264     elif search_query.startswith('@'):
265         username = search_query[1:].lower()
266         cursor.execute("SELECT user_id, username, proof, scam_type FROM scammers WHERE LOWER(username) = ?", (username,))
267         scammer_data = cursor.fetchone()
268         
269         if scammer_data:
270             user_id, username, proof, scam_type = scammer_data
271             user_info = f"ID: {user_id} | @{username}"
272             image_bytes = create_status_image('скамер', user_info)
273             
274             text = f"🚨 НАЙДЕН В БАЗЕ СКАМЕРОВ!\n\n👤 ID: `{user_id}`\n📱 Username: @{username}\n"
275             if scam_type:
276                 text += f"🎯 Тип скама: {scam_type}\n"
277             text += f"📝 Пруфы: {proof}"
278             
279             await update.message.reply_photo(
280                 photo=image_bytes,
281                 caption=text,
282                 parse_mode='Markdown'
283             )
284             return
285 
286     # Если не найден в скамерах, проверяем админов
287     if search_query.isdigit():
288         cursor.execute("SELECT admin_id, username, role FROM admins WHERE admin_id = ?", (int(search_query),))
289         admin_data = cursor.fetchone()
290         
291         if admin_data:
292             admin_id, username, role = admin_data
293             user_info = f"ID: {admin_id}" + (f" | @{username}" if username else "")
294             image_bytes = create_status_image('владелец' if role == 'owner' else 'администратор', user_info)
295             
296             role_text = "👑 ВЛАДЕЛЕЦ" if role == 'owner' else "👮 АДМИНИСТРАТОР"
297             text = f"{role_text}\n\n👤 ID: `{admin_id}`\n"
298             if username:
299                 text += f"📱 Username: @{username}\n"
300             text += f"💼 Роль: {role}"
301             
302             await update.message.reply_photo(
303                 photo=image_bytes,
304                 caption=text,
305                 parse_mode='Markdown'
306             )
307             return
308 
309     elif search_query.startswith('@'):
310         username = search_query[1:].lower()
311         cursor.execute("SELECT admin_id, username, role FROM admins WHERE LOWER(username) = ?", (username,))
312         admin_data = cursor.fetchone()
313         
314         if admin_data:
315             admin_id, username, role = admin_data
316             user_info = f"ID: {admin_id} | @{username}"
317             image_bytes = create_status_image('владелец' if role == 'owner' else 'администратор', user_info)
318             
319             role_text = "👑 ВЛАДЕЛЕЦ" if role == 'owner' else "👮 АДМИНИСТРАТОР"
320             text = f"{role_text}\n\n👤 ID: `{admin_id}`\n📱 Username: @{username}\n"
321             text += f"💼 Роль: {role}"
322             
323             await update.message.reply_photo(
324                 photo=image_bytes,
325                 caption=text,
326                 parse_mode='Markdown'
327             )
328             return
329 
330     # Если не найден нигде - обычный пользователь
331     user_info = f"Запрос: {search_query}"
332     image_bytes = create_status_image('обычный пользователь', user_info)
333     
334     text = "✅ ОБЫЧНЫЙ ПОЛЬЗОВАТЕЛЬ\n\nНе найден в базе скамеров и не является администратором."
335     
336     await update.message.reply_photo(
337         photo=image_bytes,
338         caption=text,
339         parse_mode='Markdown'
340     )
341 
342 @only_in_chats
343 async def add_scammer(update: Update, context: CallbackContext):
344     user_id = update.effective_user.id
345     
346     if not is_admin(user_id):
347         await update.message.reply_text("❌ Только администраторы могут добавлять скамеров!")
348         return
349     
350     if not context.args:
351         await update.message.reply_text(
352             "❌ Использование: /add_scammer user_id|пруфы|тип\n\n"
353             "Примеры:\n"
354             "/add_scammer 123456789|Кинул на 1000р|Невывод средств\n"
355             "/add_scammer @scammer|Обман при обмене|Фейковый обменник"
356         )
357         return
358     
359     data = ' '.join(context.args)
360     
361     try:
362         parts = data.split('|')
363         if len(parts) < 2:
364             await update.message.reply_text("❌ Неверный формат. Нужно: user_id|пруфы|тип")
365             return
366         
367         user_id_part = parts[0].strip()
368         proof = parts[1].strip()
369         scam_type = parts[2].strip() if len(parts) > 3 else "Не указан"
370         
371         if user_id_part.isdigit():
372             scammer_id = int(user_id_part)
373             username = None
374         elif user_id_part.startswith('@'):
375             username = user_id_part[1:].lower()
376             scammer_id = None
377             await update.message.reply_text("❌ Для добавления скамера нужен User ID, а не username.")
378             return
379         else:
380             await update.message.reply_text("❌ User ID должен быть числом или username начинаться с @")
381             return
382         
383         if scammer_id is None:
384             return
385         
386         cursor.execute("SELECT 1 FROM scammers WHERE user_id = ?", (scammer_id,))
387         if cursor.fetchone():
388             await update.message.reply_text("❌ Этот пользователь уже есть в базе скамеров.")
389             return
390         
391         cursor.execute("INSERT INTO scammers (user_id, username, proof, added_by, scam_type) VALUES (?, ?, ?, ?, ?)",
392                       (scammer_id, username, proof, user_id, scam_type))
393         conn.commit()
394         
395         await update.message.reply_text("✅ Скамер успешно добавлен в базу!")
396         
397     except ValueError:
398         await update.message.reply_text("❌ User ID должен быть числом")
399     except Exception as e:
400         await update.message.reply_text(f"❌ Ошибка при добавлении: {str(e)}")
401 
402 @only_in_chats
403 async def ban_user(update: Update, context: CallbackContext):
404     user_id = update.effective_user.id
405     chat_id = update.effective_chat.id
406     
407     if not is_admin(user_id):
408         await update.message.reply_text("❌ Только администраторы могут банить пользователей!")
409         return
410     
411     if not context.args or len(context.args) < 2:
412         await update.message.reply_text("❌ Использование: /ban @username причина")
413         return
414     
415     target_username = context.args[0]
416     reason = ' '.join(context.args[1:])
417     
418     if not target_username.startswith('@'):
419         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
420         return
421     
422     target_username = target_username[1:]
423     
424     # Проверяем, не является ли целевой пользователь владельцем
425     if is_target_owner(target_username):
426         await update.message.reply_text("❌ Невозможно забанить владельца!")
427         return
428     
429     try:
430         cursor.execute("INSERT INTO bans (user_id, username, reason, banned_by, chat_id) VALUES (?, ?, ?, ?, ?)",
431                       (0, target_username, reason, user_id, chat_id))
432         conn.commit()
433         
434         await update.message.reply_text(f"✅ Пользователь @{target_username} забанен!\nПричина: {reason}")
435         
436     except Exception as e:
437         await update.message.reply_text(f"❌ Ошибка при бане: {str(e)}")
438 
439 @only_in_chats
440 async def unban_user(update: Update, context: CallbackContext):
441     user_id = update.effective_user.id
442     
443     if not is_admin(user_id):
444         await update.message.reply_text("❌ Только администраторы могут разбанивать пользователей!")
445         return
446     
447     if not context.args:
448         await update.message.reply_text("❌ Использование: /unban @username")
449         return
450     
451     target_username = context.args[0]
452     
453     if not target_username.startswith('@'):
454         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
455         return
456     
457     target_username = target_username[1:]
458     
459     try:
460         cursor.execute("DELETE FROM bans WHERE username = ?", (target_username,))
461         conn.commit()
462         
463         if cursor.rowcount > 0:
464             await update.message.reply_text(f"✅ Пользователь @{target_username} разбанен!")
465         else:
466             await update.message.reply_text(f"❌ Пользователь @{target_username} не найден в списке банов.")
467         
468     except Exception as e:
469         await update.message.reply_text(f"❌ Ошибка при разбане: {str(e)}")
470 
471 @only_in_chats
472 async def warn_user(update: Update, context: CallbackContext):
473     user_id = update.effective_user.id
474     chat_id = update.effective_chat.id
475     
476     if not is_admin(user_id):
477         await update.message.reply_text("❌ Только администраторы могут выдавать варны!")
478         return
479     
480     if not context.args or len(context.args) < 2:
481         await update.message.reply_text("❌ Использование: /warn @username причина")
482         return
483     
484     target_username = context.args[0]
485     reason = ' '.join(context.args[1:])
486     
487     if not target_username.startswith('@'):
488         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
489         return
490     
491     target_username = target_username[1:]
492     
493     # Проверяем, не является ли целевой пользователь владельцем
494     if is_target_owner(target_username):
495         await update.message.reply_text("❌ Невозможно выдать варн владельцу!")
496         return
497     
498     try:
499         cursor.execute("INSERT INTO warns (user_id, username, reason, warned_by, chat_id) VALUES (?, ?, ?, ?, ?)",
500                       (0, target_username, reason, user_id, chat_id))
501         conn.commit()
502         
503         cursor.execute("SELECT COUNT(*) FROM warns WHERE username = ?", (target_username,))
504         warn_count = cursor.fetchone()[0]
505         
506         await update.message.reply_text(
507             f"⚠️ Пользователь @{target_username} получил варн!\n"
508             f"Причина: {reason}\n"
509             f"Всего варнов: {warn_count}/3"
510         )
511         
512         if warn_count >= 3:
513             cursor.execute("INSERT INTO bans (user_id, username, reason, banned_by, chat_id) VALUES (?, ?, ?, ?, ?)",
514                           (0, target_username, f"Автобан за 3 варна (последний: {reason})", user_id, chat_id))
515             cursor.execute("DELETE FROM warns WHERE username = ?", (target_username,))
516             conn.commit()
517             
518             await update.message.reply_text(
519                 f"🚨 АВТОМАТИЧЕСКИЙ БАН!\n"
520                 f"Пользователь @{target_username} получил бан за 3 варна.\n"
521                 f"Причина последнего варна: {reason}"
522             )
523         
524     except Exception as e:
525         await update.message.reply_text(f"❌ Ошибка при выдаче варна: {str(e)}")
526 
527 @only_in_chats
528 async def mute_user(update: Update, context: CallbackContext):
529     user_id = update.effective_user.id
530     chat_id = update.effective_chat.id
531     
532     if not is_admin(user_id):
533         await update.message.reply_text("❌ Только администраторы могут мутить пользователей!")
534         return
535     
536     if not context.args or len(context.args) < 3:
537         await update.message.reply_text("❌ Использование: /mute @username время причина\n\nПримеры:\n/mute @username 1h Флуд\n/mute @username 30m Реклама")
538         return
539     
540     target_username = context.args[0]
541     time_str = context.args[1]
542     reason = ' '.join(context.args[2:])
543     
544     if not target_username.startswith('@'):
545         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
546         return
547     
548     target_username = target_username[1:]
549     
550     # Проверяем, не является ли целевой пользователь владельцем
551     if is_target_owner(target_username):
552         await update.message.reply_text("❌ Невозможно замутить владельца!")
553         return
554     
555     try:
556         if time_str.endswith('m'):
557             minutes = int(time_str[:-1])
558             mute_duration = timedelta(minutes=minutes)
559         elif time_str.endswith('h'):
560             hours = int(time_str[:-1])
561             mute_duration = timedelta(hours=hours)
562         elif time_str.endswith('d'):
563             days = int(time_str[:-1])
564             mute_duration = timedelta(days=days)
565         else:
566             await update.message.reply_text("❌ Неверный формат времени. Используйте: 30m, 1h, 1d")
567             return
568         
569         unmute_date = datetime.now() + mute_duration
570         
571         cursor.execute("INSERT INTO mutes (user_id, username, reason, muted_by, unmute_date, chat_id) VALUES (?, ?, ?, ?, ?, ?)",
572                       (0, target_username, reason, user_id, unmute_date, chat_id))
573         conn.commit()
574         
575         await update.message.reply_text(
576             f"🔇 Пользователь @{target_username} замьючен!\n"
577             f"Время: {time_str}\n"
578             f"Причина: {reason}\n"
579             f"Размут: {unmute_date.strftime('%d.%m.%Y %H:%M')}"
580         )
581         
582     except ValueError:
583         await update.message.reply_text("❌ Неверный формат времени. Используйте: 30m, 1h, 1d")
584     except Exception as e:
585         await update.message.reply_text(f"❌ Ошибка при муте: {str(e)}")
586 
587 @only_in_chats
588 async def unmute_user(update: Update, context: CallbackContext):
589     user_id = update.effective_user.id
590     
591     if not is_admin(user_id):
592         await update.message.reply_text("❌ Только администраторы могут размучивать пользователей!")
593         return
594     
595     if not context.args:
596         await update.message.reply_text("❌ Использование: /unmute @username")
597         return
598     
599     target_username = context.args[0]
600     
601     if not target_username.startswith('@'):
602         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
603         return
604     
605     target_username = target_username[1:]
606     
607     try:
608         cursor.execute("DELETE FROM mutes WHERE username = ?", (target_username,))
609         conn.commit()
610         
611         if cursor.rowcount > 0:
612             await update.message.reply_text(f"🔊 Пользователь @{target_username} размьючен!")
613         else:
614             await update.message.reply_text(f"❌ Пользователь @{target_username} не найден в списке мутов.")
615         
616     except Exception as e:
617         await update.message.reply_text(f"❌ Ошибка при размуте: {str(e)}")
618 
619 @only_in_chats
620 async def check_warns(update: Update, context: CallbackContext):
621     user_id = update.effective_user.id
622     
623     if not is_admin(user_id):
624         await update.message.reply_text("❌ Только администраторы могут просматривать варны!")
625         return
626     
627     if not context.args:
628         await update.message.reply_text("❌ Использование: /warns @username")
629         return
630     
631     target_username = context.args[0]
632     
633     if not target_username.startswith('@'):
634         await update.message.reply_text("❌ Укажите username пользователя (начинается с @)")
635         return
636     
637     target_username = target_username[1:]
638     
639     try:
640         cursor.execute("SELECT reason, warned_by, warn_date FROM warns WHERE username = ? ORDER BY warn_date DESC", (target_username,))
641         warns = cursor.fetchall()
642         
643         cursor.execute("SELECT COUNT(*) FROM warns WHERE username = ?", (target_username,))
644         warn_count = cursor.fetchone()[0]
645         
646         if not warns:
647             await update.message.reply_text(f"✅ У @{target_username} нет варнов.")
648             return
649         
650         text = f"⚠️ Варны пользователя @{target_username} ({warn_count}/3):\n\n"
651         
652         for i, (reason, warned_by, warn_date) in enumerate(warns, 1):
653             text += f"{i}. {reason}\n"
654             text += f"   Выдал: {warned_by} | {warn_date[:16]}\n\n"
655         
656         await update.message.reply_text(text)
657         
658     except Exception as e:
659         await update.message.reply_text(f"❌ Ошибка при проверке варнов: {str(e)}")
660 
661 @only_in_chats
662 async def ban_list(update: Update, context: CallbackContext):
663     user_id = update.effective_user.id
664     
665     if not is_admin(user_id):
666         await update.message.reply_text("❌ Только администраторы могут просматривать список банов!")
667         return
668     
669     try:
670         cursor.execute("SELECT username, reason, banned_by, ban_date FROM bans ORDER BY ban_date DESC")
671         bans = cursor.fetchall()
672         
673         if not bans:
674             await update.message.reply_text("📭 Список банов пуст.")
675             return
676         
677         text = "🚨 Список забаненных пользователей:\n\n"
678         
679         for username, reason, banned_by, ban_date in bans:
680             text += f"👤 @{username}\n"
681             text += f"📝 Причина: {reason}\n"
682             text += f"👮 Забанен: {banned_by}\n"
683             text += f"📅 Дата: {ban_date[:16]}\n"
684             text += "─" * 30 + "\n"
685         
686         await update.message.reply_text(text)
687         
688     except Exception as e:
689         await update.message.reply_text(f"❌ Ошибка при получении списка банов: {str(e)}")
690 
691 @only_in_chats
692 async def add_admin(update: Update, context: CallbackContext):
693     user_id = update.effective_user.id
694     
695     if not is_owner(user_id):
696         await update.message.reply_text("❌ Только владелец может добавлять администраторов!")
697         return
698     
699     if not context.args:
700         await update.message.reply_text("❌ Использование: /add_admin @username или /add_admin 123456789")
701         return
702     
703     target = context.args[0]
704     
705     try:
706         if target.isdigit():
707             admin_id = int(target)
708             cursor.execute("INSERT OR REPLACE INTO admins (admin_id, role) VALUES (?, 'admin')", (admin_id,))
709             conn.commit()
710             await update.message.reply_text(f"✅ Администратор добавлен! ID: {admin_id}")
711             
712         elif target.startswith('@'):
713             username = target[1:]
714             await update.message.reply_text(
715                 f"❌ Для добавления администратора нужен User ID.\n\n"
716                 f"Попросите пользователя @{username} отправить свой ID (можно узнать через @userinfobot)"
717             )
718         else:
719             await update.message.reply_text("❌ Неверный формат. Используйте: /add_admin @username или /add_admin 123456789")
720             
721     except Exception as e:
722         await update.message.reply_text(f"❌ Ошибка: {str(e)}")
723 
724 @only_in_chats
725 async def add_owner(update: Update, context: CallbackContext):
726     user_id = update.effective_user.id
727     
728     if not is_owner(user_id):
729         await update.message.reply_text("❌ Только владелец может добавлять других владельцев!")
730         return
731     
732     if not context.args:
733         await update.message.reply_text("❌ Использование: /add_owner @username или /add_owner 123456789")
734         return
735     
736     target = context.args[0]
737     
738     try:
739         if target.isdigit():
740             owner_id = int(target)
741             cursor.execute("INSERT OR REPLACE INTO admins (admin_id, role) VALUES (?, 'owner')", (owner_id,))
742             conn.commit()
743             await update.message.reply_text(f"✅ Владелец добавлен! ID: {owner_id}")
744             
745         elif target.startswith('@'):
746             username = target[1:]
747             await update.message.reply_text(
748                 f"❌ Для добавления владельца нужен User ID.\n\n"
749                 f"Попросите пользователя @{username} отправить свой ID (можно узнать через @userinfobot)"
750             )
751         else:
752             await update.message.reply_text("❌ Неверный формат. Используйте: /add_owner @username или /add_owner 123456789")
753             
754     except Exception as e:
755         await update.message.reply_text(f"❌ Ошибка: {str(e)}")
756 
757 @only_in_chats
758 async def list_admins(update: Update, context: CallbackContext):
759     user_id = update.effective_user.id
760     
761     if not is_owner(user_id):
762         await update.message.reply_text("❌ Только владелец может просматривать список администраторов!")
763         return
764     
765     cursor.execute("SELECT admin_id, username, role FROM admins ORDER BY role DESC, admin_id")
766     admins = cursor.fetchall()
767     
768     if not admins:
769         await update.message.reply_text("📭 В базе нет администраторов.")
770         return
771     
772     text = "👥 Список администраторов:\n\n"
773     for admin in admins:
774         admin_id, username, role = admin
775         role_icon = "👑" if role == 'owner' else "👮"
776         username_display = f"@{username}" if username else f"ID: {admin_id}"
777         text += f"{role_icon} {username_display} ({role})\n"
778     
779     await update.message.reply_text(text)
780 
781 @only_in_chats
782 async def stats(update: Update, context: CallbackContext):
783     cursor.execute("SELECT COUNT(*) FROM scammers")
784     total_scammers = cursor.fetchone()[0]
785     
786     cursor.execute("SELECT COUNT(*) FROM scammers WHERE date(added_date) = date('now')")
787     today_scammers = cursor.fetchone()[0]
788     
789     cursor.execute("SELECT COUNT(*) FROM admins")
790     total_admins = cursor.fetchone()[0]
791     
792     cursor.execute("SELECT COUNT(*) FROM admins WHERE role = 'owner'")
793     total_owners = cursor.fetchone()[0]
794     
795     cursor.execute("SELECT COUNT(*) FROM bans")
796     total_bans = cursor.fetchone()[0]
797     
798     cursor.execute("SELECT COUNT(*) FROM warns")
799     total_warns = cursor.fetchone()[0]
800     
801     cursor.execute("SELECT COUNT(*) FROM mutes")
802     total_mutes = cursor.fetchone()[0]
803     
804     text = (
805         "📊 СТАТИСТИКА БАЗЫ СКАМЕРОВ\n\n"
806         f"• 🚨 Всего скамеров: {total_scammers}\n"
807         f"• 📅 Добавлено сегодня: {today_scammers}\n"
808         f"• 👮 Всего администраторов: {total_admins}\n"
809         f"• 👑 Владельцев: {total_owners}\n"
810         f"• 🔨 Активных банов: {total_bans}\n"
811         f"• ⚠️ Всего варнов: {total_warns}\n"
812         f"• 🔇 Активных мутов: {total_mutes}"
813     )
814     
815     await update.message.reply_text(text)
816 
817 # Обработчик для личных сообщений
818 async def private_chat_handler(update: Update, context: CallbackContext):
819     if update.effective_chat.type == 'private':
820         await update.message.reply_text(
821             "❌ Этот бот работает только в чатах и группах!\n\n"
822             "Добавьте этого бота в ваш чат, чтобы использовать его функции.\n\n"
823             "Для этого:\n"
824             "1. Перейдите в нужный чат\n"
825             "2. Добавьте бота в участники\n"
826             "3. Используйте команды в чате"
827         )
828 
829 def main():
830     init_db()
831     app = Application.builder().token(BOT_TOKEN).build()
832     
833     # Основные команды
834     app.add_handler(CommandHandler("start", start))
835     app.add_handler(CommandHandler("help", help_command))
836     app.add_handler(CommandHandler("check", check_user))
837     app.add_handler(CommandHandler("stats", stats))
838     
839     # Команды модерации
840     app.add_handler(CommandHandler("ban", ban_user))
841     app.add_handler(CommandHandler("unban", unban_user))
842     app.add_handler(CommandHandler("warn", warn_user))
843     app.add_handler(CommandHandler("mute", mute_user))
844     app.add_handler(CommandHandler("unmute", unmute_user))
845     app.add_handler(CommandHandler("warns", check_warns))
846     app.add_handler(CommandHandler("banlist", ban_list))
847     app.add_handler(CommandHandler("add_scammer", add_scammer))
848     
849     # Команды владельца
850     app.add_handler(CommandHandler("add_admin", add_admin))
851     app.add_handler(CommandHandler("add_owner", add_owner))
852     app.add_handler(CommandHandler("list_admins", list_admins))
853     
854     # Обработчик для личных сообщений
855     app.add_handler(MessageHandler(
856         filters.TEXT & filters.ChatType.PRIVATE & filters.COMMAND, 
857         private_chat_handler
858     ))
859     
860     print("🛡️ Бот базы скамеров запускается...")
861     print("✅ Работает только в чатах")
862     print("✅ Защита владельца активирована")
863     print("✅ Система модерации готова")
864     app.run_polling()
865 
866 if __name__ == '__main__':
867     main()
