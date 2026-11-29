-- ============================================================
-- EdCar 常用 SQL 查詢
--
-- 用法（VS Code + SQLite 擴充套件 alexcvzz）：
--   1. ⌘+Shift+P → SQLite: Open Database → 選 data/cars.db
--   2. 選取想執行的「一段」SQL（連同最後的分號）
--   3. 右鍵 → Run Query
--
-- 注意：一次只選一段，否則通常只會顯示最後一個結果。
-- 所有查詢預設為唯讀，安全可在網站運行時執行。
-- ============================================================


-- 1. 資料總覽（每張表有幾筆）
select 'users'      as 資料表, count(*) as 筆數 from users
union all
select 'cars',       count(*) from cars
union all
select 'car_images', count(*) from car_images
union all
select 'favorites',  count(*) from favorites;


-- 2. 車輛狀態分佈
select status as 狀態, count(*) as 數量
from cars
group by status
order by 數量 desc;


-- 3. 所有車輛連賣家資料
select
    c.id            as 編號,
    c.title         as 標題,
    c.brand         as 品牌,
    c.year          as 年份,
    c.price         as 價錢,
    c.status        as 狀態,
    u.name          as 賣家,
    u.phone         as 電話
from cars c
join users u on u.id = c.user_id
order by c.id desc;


-- 4. 待審核車輛（後台需要處理的）
select
    c.id, c.title, c.price, c.created_at,
    u.name as 賣家, u.email
from cars c
join users u on u.id = c.user_id
where c.status = 'pending'
order by c.created_at asc;


-- 5. 待審核超過 3 天的車輛（可跟進）
select id, title, created_at
from cars
where status = 'pending'
  and created_at <= datetime('now', 'localtime', '-3 days')
order by created_at asc;


-- 6. 每部車的圖片數量（可找出沒有圖片的車）
select
    c.id,
    c.title,
    count(i.id) as 圖片數
from cars c
left join car_images i on i.car_id = c.id
group by c.id
order by 圖片數 asc, c.id;


-- 7. 收藏紀錄
select
    u.name  as 用戶,
    u.email,
    c.title as 車輛,
    f.created_at as 收藏時間
from favorites f
join users u on u.id = f.user_id
join cars  c on c.id = f.car_id
order by f.created_at desc;


-- 8. 品牌統計（只計售賣中）
select
    brand             as 品牌,
    count(*)          as 數量,
    min(price)        as 最低價,
    max(price)        as 最高價,
    round(avg(price)) as 平均價
from cars
where status = 'active'
group by brand
order by 數量 desc, 品牌;


-- 9. 售賣中車輛的價錢／年份概況
select
    count(*)          as 車輛數,
    min(price)        as 最低價,
    max(price)        as 最高價,
    round(avg(price)) as 平均價,
    min(year)         as 最舊年份,
    max(year)         as 最新年份
from cars
where status = 'active';


-- 10. 瀏覽次數最多的車輛
select id, title, views as 瀏覽次數, status
from cars
order by views desc
limit 10;


-- 11. 關鍵字搜尋（把 Toyota 改成想找的字）
select id, title, price, status
from cars
where title like '%Toyota%'
   or description like '%Toyota%'
order by id desc;


-- 12. 用戶列表（不含密碼雜湊）
select id, email, name, phone, role, created_at
from users
order by id;


-- 13. 管理員帳號
select id, email, name, created_at
from users
where role = 'admin';


-- 14. 最近 7 天的新刊登
select id, title, status, created_at
from cars
where created_at >= datetime('now', 'localtime', '-7 days')
order by created_at desc;


-- 15. 被拒絕的車輛及原因
select id, title, reject_reason as 拒絕原因, updated_at
from cars
where status = 'rejected';


-- 16. 每位賣家的刊登數量
select
    u.id, u.name, u.email,
    count(c.id) as 刊登數
from users u
left join cars c on c.user_id = u.id
group by u.id
order by 刊登數 desc;


-- 17. 檢查重複的圖片檔名（正常應該沒有結果）
select filename, count(*) as n
from car_images
group by filename
having n > 1;


-- 18. 檢查沒有對應車輛的圖片紀錄（正常應該沒有結果）
select i.*
from car_images i
left join cars c on c.id = i.car_id
where c.id is null;


-- 19. 檢查收藏了非售賣中車輛的紀錄
select f.user_id, f.car_id, c.status
from favorites f
join cars c on c.id = f.car_id
where c.status != 'active';


-- ============================================================
-- 以下為「寫入」範例，預設全部註解。
-- 確定要改才取消註解，並建議先停掉網站伺服器。
-- 直接改資料會繞過網站的驗證與審核流程。
-- ============================================================

-- 20. 通過某部車的審核（把 16 改成實際 id）
-- update cars
-- set status = 'active', reject_reason = '', updated_at = datetime('now', 'localtime')
-- where id = 16;

-- 21. 標記某部車已售
-- update cars
-- set status = 'sold', updated_at = datetime('now', 'localtime')
-- where id = 16;

-- 22. 刪除某部車
-- 注意：sqlite3 CLI 預設不開啟外鍵，刪除前先執行 PRAGMA。
-- 圖片實體檔案仍要自行到 uploads/ 刪除。
-- pragma foreign_keys = on;
-- delete from cars where id = 16;

-- 23. 備份資料庫（在終端機執行，不是 SQL）
-- sqlite3 data/cars.db ".backup 'data/cars-backup.db'"
