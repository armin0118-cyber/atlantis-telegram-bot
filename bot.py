import os, sqlite3, asyncio
from pathlib import Path
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', '0'))
DB = os.getenv('DB_PATH', 'atlantis.db')
ASSETS = Path(__file__).parent / 'assets'
if not TOKEN:
    raise RuntimeError('Please set BOT_TOKEN environment variable')

PRODUCTS = [
 (1,'زیتون شکسته سنتی','انواع زیتون',280000,'کیلوگرم','olive_prices.png'),
 (2,'زیتون کنسروی ممتاز','انواع زیتون',295000,'کیلوگرم','olive_prices.png'),
 (3,'روغن زیتون فرابکر خالص','روغن زیتون',1800000,'لیتر','shop_products_1.png'),
 (4,'رب زرشک','رب‌های محلی',450000,'کیلوگرم','shop_products_2.png'),
 (5,'زیتون پرورده','انواع زیتون',0,'کیلوگرم','shop_products_1.png'),
 (6,'چای ایرانی','چای ایرانی',0,'بسته','shop_products_1.png'),
 (7,'مرباهای محلی','مربا و محصولات جنگلی',0,'شیشه','shop_products_2.png'),
 (8,'لواشک و ترشک','لواشک و ترشک',0,'بسته','shop_products_2.png'),
 (9,'ترشی و سیرترشی','ترشیجات',0,'کیلوگرم','shop_products_1.png'),
]
CATEGORIES=['انواع زیتون','روغن زیتون','رب‌های محلی','مربا و محصولات جنگلی','لواشک و ترشک','چای ایرانی','ترشیجات']
checkout_state={}

def conn():
    c=sqlite3.connect(DB)
    c.execute('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,category TEXT,price INTEGER,unit TEXT,image TEXT,active INTEGER DEFAULT 1)''')
    c.execute('''CREATE TABLE IF NOT EXISTS cart(user_id INTEGER,product_id INTEGER,qty REAL,PRIMARY KEY(user_id,product_id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,customer TEXT,phone TEXT,address TEXT,items TEXT,total INTEGER,status TEXT DEFAULT 'جدید')''')
    if c.execute('SELECT COUNT(*) FROM products').fetchone()[0]==0:
        c.executemany('INSERT INTO products(id,name,category,price,unit,image) VALUES(?,?,?,?,?,?)',PRODUCTS)
    c.commit(); return c

def toman(n): return f'{int(n):,} تومان'
def home_kb():
    b=InlineKeyboardBuilder(); b.button(text='🛍 مشاهده محصولات',callback_data='cats'); b.button(text='🧺 سبد خرید',callback_data='cart'); b.button(text='📍 آدرس و تماس',callback_data='contact'); b.adjust(1); return b.as_markup()
bot=Bot(TOKEN); dp=Dispatcher()

@dp.message(CommandStart())
async def start(m:Message):
    await m.answer('به فروشگاه تلگرامی سوغات سرای نورتجلی (آتلانتیس) خوش آمدید 🌿\nطعم اصیل شمال، با قیمت مناسب و کیفیت عالی.',reply_markup=home_kb())

@dp.callback_query(F.data=='contact')
async def contact(q:CallbackQuery):
    await q.message.answer('🏪 سوغات سرای نورتجلی (آتلانتیس)\n📍 نوشهر، گردکل، خیابان غزالی، روبه‌روی بن‌بست الغدیر، جنب الکتریکی\n☎️ 09306380118\n📷 @atlantis_farm_shop\n\nارسال به نوشهر و چالوس و سراسر کشور با پست، تیپاکس، چاپار و دکا پست.')
    await q.answer()

@dp.callback_query(F.data=='cats')
async def cats(q:CallbackQuery):
    b=InlineKeyboardBuilder()
    for x in CATEGORIES: b.button(text=x,callback_data='cat:'+x)
    b.button(text='⬅️ منوی اصلی',callback_data='home'); b.adjust(1)
    await q.message.answer('گروه محصولات را انتخاب کنید:',reply_markup=b.as_markup()); await q.answer()

@dp.callback_query(F.data=='home')
async def home(q:CallbackQuery): await q.message.answer('منوی اصلی:',reply_markup=home_kb()); await q.answer()

@dp.callback_query(F.data.startswith('cat:'))
async def category(q:CallbackQuery):
    cat=q.data[4:]; c=conn(); rows=c.execute('SELECT id,name,price,unit FROM products WHERE category=? AND active=1',(cat,)).fetchall(); c.close()
    b=InlineKeyboardBuilder()
    for pid,name,price,unit in rows:
        b.button(text=f'{name} — {toman(price)}/{unit}' if price else f'{name} — استعلام قیمت',callback_data=f'p:{pid}')
    b.button(text='⬅️ گروه‌ها',callback_data='cats'); b.adjust(1)
    await q.message.answer(f'محصولات «{cat}»:',reply_markup=b.as_markup()); await q.answer()

@dp.callback_query(F.data.startswith('p:'))
async def product(q:CallbackQuery):
    pid=int(q.data.split(':')[1]); c=conn(); row=c.execute('SELECT name,category,price,unit,image FROM products WHERE id=?',(pid,)).fetchone(); c.close()
    if not row: await q.answer('محصول پیدا نشد',show_alert=True); return
    name,cat,price,unit,img=row
    price_text=f'قیمت: {toman(price)} برای هر {unit}' if price else 'قیمت: برای اطلاع از قیمت روز با فروشگاه تماس بگیرید.'
    kb=InlineKeyboardBuilder(); kb.button(text='➕ افزودن یک واحد به سبد',callback_data=f'add:{pid}'); kb.button(text='⬅️ بازگشت به گروه',callback_data='cat:'+cat); kb.adjust(1)
    photo=ASSETS/img
    caption=f'🫒 {name}\n{price_text}\n\nبرای سفارش، محصول را به سبد خرید اضافه کنید.'
    if photo.exists(): await q.message.answer_photo(FSInputFile(photo),caption=caption,reply_markup=kb.as_markup())
    else: await q.message.answer(caption,reply_markup=kb.as_markup())
    await q.answer()

@dp.callback_query(F.data.startswith('add:'))
async def add(q:CallbackQuery):
    pid=int(q.data.split(':')[1]); c=conn(); r=c.execute('SELECT price FROM products WHERE id=?',(pid,)).fetchone()
    if not r or r[0]<=0: c.close(); await q.answer('قیمت این کالا هنوز ثبت نشده؛ برای استعلام تماس بگیرید.',show_alert=True); return
    c.execute('INSERT INTO cart VALUES(?,?,1) ON CONFLICT(user_id,product_id) DO UPDATE SET qty=qty+1',(q.from_user.id,pid)); c.commit(); c.close(); await q.answer('به سبد خرید اضافه شد ✅')

@dp.callback_query(F.data=='cart')
async def cart(q:CallbackQuery):
    c=conn(); rows=c.execute('SELECT p.name,p.price,p.unit,ca.qty FROM cart ca JOIN products p ON p.id=ca.product_id WHERE ca.user_id=?',(q.from_user.id,)).fetchall(); c.close()
    if not rows: await q.message.answer('سبد خرید شما خالی است.',reply_markup=home_kb()); await q.answer(); return
    total=0; lines=['🧺 سبد خرید شما:']
    for n,p,u,qty in rows:
        sub=int(p*qty); total+=sub; lines.append(f'• {n}: {qty:g} {u} = {toman(sub)}')
    lines.append(f'\nمجموع کالاها: {toman(total)}')
    b=InlineKeyboardBuilder(); b.button(text='✅ ثبت سفارش',callback_data='checkout'); b.button(text='🗑 خالی کردن سبد',callback_data='clear'); b.button(text='ادامه خرید',callback_data='cats'); b.adjust(1)
    await q.message.answer('\n'.join(lines),reply_markup=b.as_markup()); await q.answer()

@dp.callback_query(F.data=='clear')
async def clear(q:CallbackQuery):
    c=conn(); c.execute('DELETE FROM cart WHERE user_id=?',(q.from_user.id,)); c.commit(); c.close(); await q.message.answer('سبد خرید خالی شد.',reply_markup=home_kb()); await q.answer()

@dp.callback_query(F.data=='checkout')
async def checkout(q:CallbackQuery):
    c=conn(); n=c.execute('SELECT COUNT(*) FROM cart WHERE user_id=?',(q.from_user.id,)).fetchone()[0]; c.close()
    if not n: await q.answer('سبد خرید خالی است.',show_alert=True); return
    checkout_state[q.from_user.id]={'step':'name'}; await q.message.answer('نام و نام خانوادگی خود را ارسال کنید:'); await q.answer()

@dp.message()
async def collect(m:Message):
    s=checkout_state.get(m.from_user.id)
    if not s or not m.text: return
    if s['step']=='name': s.update(step='phone',name=m.text.strip()); await m.answer('شماره تماس خود را ارسال کنید:')
    elif s['step']=='phone': s.update(step='address',phone=m.text.strip()); await m.answer('آدرس کامل و کدپستی (در صورت امکان) را ارسال کنید:')
    elif s['step']=='address':
        address=m.text.strip(); c=conn(); rows=c.execute('SELECT p.name,p.price,p.unit,ca.qty FROM cart ca JOIN products p ON p.id=ca.product_id WHERE ca.user_id=?',(m.from_user.id,)).fetchall()
        total=sum(int(p*q) for _,p,_,q in rows); items=' | '.join(f'{n}: {q:g} {u}' for n,_,u,q in rows)
        cur=c.execute('INSERT INTO orders(user_id,customer,phone,address,items,total) VALUES(?,?,?,?,?,?)',(m.from_user.id,s['name'],s['phone'],address,items,total)); oid=cur.lastrowid
        c.execute('DELETE FROM cart WHERE user_id=?',(m.from_user.id,)); c.commit(); c.close(); checkout_state.pop(m.from_user.id,None)
        await m.answer(f'سفارش شما با شماره {oid} ثبت شد ✅\nمبلغ کالاها: {toman(total)}\nهزینه ارسال و روش پرداخت پس از هماهنگی فروشگاه اعلام می‌شود.')
        if ADMIN_ID:
            await bot.send_message(ADMIN_ID,f'🛎 سفارش جدید #{oid}\nنام: {s["name"]}\nتلفن: {s["phone"]}\nآدرس: {address}\nاقلام: {items}\nمبلغ کالاها: {toman(total)}\nشناسه تلگرام: {m.from_user.id}')

@dp.message(Command('products'))
async def products(m:Message):
    if m.from_user.id!=ADMIN_ID: return
    c=conn(); rows=c.execute('SELECT id,name,price,unit FROM products ORDER BY id').fetchall(); c.close()
    await m.answer('\n'.join(f'{i}. {n}: {toman(p)}/{u}' if p else f'{i}. {n}: قیمت ثبت نشده' for i,n,p,u in rows))

@dp.message(Command('setprice'))
async def setprice(m:Message):
    if m.from_user.id!=ADMIN_ID: return
    a=(m.text or '').split()
    if len(a)!=3 or not a[1].isdigit() or not a[2].isdigit(): await m.answer('نمونه: /setprice 5 350000'); return
    c=conn(); c.execute('UPDATE products SET price=? WHERE id=?',(int(a[2]),int(a[1]))); c.commit(); c.close(); await m.answer('قیمت به‌روزرسانی شد.')

@dp.message(Command('orders'))
async def orders(m:Message):
    if m.from_user.id!=ADMIN_ID: return
    c=conn(); rows=c.execute('SELECT id,customer,phone,items,total,status FROM orders ORDER BY id DESC LIMIT 20').fetchall(); c.close()
    if not rows: await m.answer('هنوز سفارشی ثبت نشده.'); return
    for r in rows: await m.answer(f'سفارش #{r[0]} | {r[5]}\n{r[1]} | {r[2]}\n{r[3]}\n{toman(r[4])}')

async def main(): await dp.start_polling(bot)
if __name__=='__main__': asyncio.run(main())
