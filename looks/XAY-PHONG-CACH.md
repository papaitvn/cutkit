# Tự xây một phong cách

_English (bản chính): [`BUILD-A-STYLE.md`](BUILD-A-STYLE.md) – cùng nội dung, sửa bên nào thì sửa cả hai._

Một phong cách là một bộ chỉ đạo mỹ thuật đầy đủ cho một nhóm ngành: màu, phông, cách chữ và ảnh chuyển động, và khoảng
mười hai kiểu cảnh thiết kế trọn khung hình. Cutkit đi kèm vài phong cách làm sẵn; trang này chỉ cách xây thêm phong cách
của riêng bạn – cho ngành của bạn, quán của bạn, kênh của bạn – bằng chính bộ đồ nghề đã dựng các phong cách có sẵn.

Bạn không cần tự gõ mã. Việc của bạn là RA ĐỀ cho rõ và NHÌN kết quả cho kỹ; agent viết, chụp, sửa.
Phần hợp đồng kỹ thuật (film.json, cách viết một cảnh, `CK.*`) nằm ở `looks/README.md` – agent đọc phần đó.

## 1. Ra đề: năm dòng trước khi làm gì khác

Đề bài tốt tả ĐỒ VẬT, không tả tính từ. «Sang trọng, hiện đại, trẻ trung» không giúp gì; «nhãn in mộc trên thùng gỗ,
thẻ treo buộc dây, phiếu cân ngoài chợ» thì giúp.

1. **Thế giới đồ vật** – ngành này người ta cầm, treo, dán, in cái gì? Lấy 5–7 thứ có thật (biển hiệu, hoá đơn, thẻ tên,
   bảng phấn, tem, vé, nhãn giá, sổ tay…). Mỗi thứ sẽ thành một kiểu cảnh hoặc một chi tiết.
2. **Một màu nhấn** – nền + mực + ĐÚNG MỘT màu nhấn mà bạn chốt bằng mã màu. Thêm màu thứ hai chỉ khi nó có việc riêng
   (vd đỏ cho giá tiền, xanh cho địa điểm).
3. **Hai phông có tên** – một phông tiêu đề có cá tính, một phông đọc. Cả hai phải có ĐỦ dấu tiếng Việt, kể cả dấu chồng
   trên chữ hoa (Ễ, Ộ, Ữ, Ề). `look.py check` kiểm phông CÓ đủ các chữ đó (nhiều phông đẹp không qua được); còn dấu có bị
   cắt ở mép trên hay không thì chỉ nhìn ảnh mẫu mới biết – thử một tiêu đề in hoa có «Ễ», «Ộ» ở dòng đầu.
4. **Một khoảnh khắc chữ ký** – chuyển động mà nhìn là nhận ra phong cách này (con dấu đóng xuống, thẻ lật, nét phấn tự vẽ).
   Dùng tiết kiệm: một, hai lần mỗi phim.
5. **Không được giống gì** – mở tờ ảnh mẫu của các phong cách đang có (`look.py list`, rồi `looks/<id>/posters/_sheet.jpg`)
   và ghi rõ phong cách mới phải khác chúng ở đâu. Thiếu dòng này, cái gì cũng trôi về cùng một kiểu.

## 2. Tạo khung

```
PY scripts/look.py new <id> --name "Tên phong cách" [--from <phong cách làm khung>]
```

Lệnh tạo `$CUTKIT_HOME/looks/<id>/` (nằm ngoài bộ công cụ – cập nhật Cutkit không đụng tới) gồm `look.json`, `look.css`,
`look.js`, phông và ba cảnh mẫu (mở, ảnh + nhãn, kết) chép từ một phong cách có sẵn để có thứ chạy được ngay.
**Đó là khung, chưa phải phong cách của bạn** – chỉ đổi màu rồi dừng thì bạn có một bản sao nhạt. Giữ lại: cấu trúc tệp; thay hết: bảng màu, phông, bố cục và chuyển động
của ba cảnh. Các trường của `look.json` được tả ở `looks/README.md` › «Hợp đồng của một phong cách»; với phong cách tự xây,
`industries` để trống được – `keywords` (những chữ người dùng hay nói về ngành của bạn) mới là thứ `look.py pick` dùng.

**Đồ nghề đã có trong kit – đừng dán bản riêng.** Co chữ cho vừa hộp (có tự xuống dòng), co một dòng, chờ phông nạp, đọc và
đếm số theo cách viết Việt («1.250», «4,8», «2,1 triệu»), tách danh sách và mốc giờ, ngẫu nhiên có hạt giống, sắc độ từ màu
nhấn, tạo phần tử DOM / SVG: `CK.ready`, `CK.fitBox`, `CK.fitLine`, `CK.parseNum`, `CK.countTo`, `CK.list`, `CK.times`,
`CK.rng`, `CK.tones`, `CK.el`, `CK.svg` (`looks/README.md` › `CK.*`). `look.js` của khung giữ chuyển cảnh và chuyển động của
phong cách mẫu; tên hàm tiện ích cũ (vd `VC.wrap`) chỉ còn là một dòng trỏ về kit để ba cảnh mẫu vẫn chạy – cảnh mới gọi
thẳng `CK.*`. `look.js` của bạn chỉ chứa thứ của riêng bạn: chuyển cảnh và khoảnh khắc chữ ký.

## 3. Cảnh phải có

`look.py check <id>` nói còn thiếu gì. **ĐẠT ở bước này chỉ là đủ cấu trúc** (đủ vai câu, đủ tệp, phông có dấu) – nó không
nhìn được đẹp xấu, tương phản hay chữ tràn; phần đó là vòng chụp – nhìn – sửa ở mục 4. Mức tối thiểu:

| Vai câu | Cảnh | Ghi chú |
|---|---|---|
| Câu mở (`hook`) | 2 kiểu | một kiểu chữ dẫn, một kiểu ảnh dẫn |
| Ảnh / clip | 3 bố cục khác hẳn | phủ khung · đóng khung hay cắt hình · nhiều ảnh; **một kiểu cho thấy TRỌN ảnh ngang** |
| Chữ chiếm khung (`turn` / `quote` / `payoff`) | 1 | cả khung là chữ |
| Số liệu (`stat`) | 1 | con số thật đếm lên – số chỉ lấy từ đề bài |
| Danh sách (`list`) | 1 | viết «Bước 1», «Lý do 2» – không viết «01», «1/3» |
| So sánh (`compare`) | 1 | hai ảnh hoặc hai phương án |
| Kết (`cta`) | 1 | lời kêu gọi; số điện thoại, địa chỉ chỉ lấy từ thương hiệu |

Mỗi cảnh **thiết kế cả khung** 1080×1920: không phải «ảnh nền + một nhãn nhỏ». Phần ba dưới của khung không để trống.

## 4. Vòng chụp – nhìn – sửa (đây mới là công việc)

```
PY scripts/look.py posters <id> --mid          # mỗi cảnh một ảnh + ảnh giữa chuyển động → posters/_sheet.jpg
PY scripts/look.py posters <id> --only a,b     # chỉ chụp lại các cảnh vừa sửa
PY scripts/look.py posters <id> --reel         # phim các cảnh nối nhau – xem chuyển động, chuyển cảnh
PY scripts/look.py posters <id> --fx           # 13 hiệu ứng chữ có tên chạy trên phong cách của bạn
PY scripts/look.py check <id>                  # phải ra ĐẠT
```

Mở `posters/_sheet.jpg` và NHÌN – bạn và agent đều phải nhìn. Ba, bốn vòng là bình thường. Mười lỗi gặp nhiều nhất:

1. Chữ tràn khung hoặc bị cắt dấu ở dòng trên cùng.
2. Chữ nhỏ quá: tiêu đề cảnh dưới 72 px, chữ đọc dưới 28 px.
3. Chữ chìm vào ảnh – thiếu nền đỡ; tương phản phải từ 4,5 : 1.
4. Nửa dưới khung trống.
5. Hai cảnh trông như nhau (cùng bố cục «chữ trên, ảnh dưới»).
6. Cảnh chủ lực – thứ làm nên phong cách – lại là thứ nhỏ nhất trên màn hình. Cho nó chiếm khung.
7. Ảnh ngang bị cắt chỉ còn một dải giữa.
8. Trông như một trang web: thẻ bo góc mờ kính, nhãn hình viên thuốc, dấu tích trong vòng tròn.
9. Chữ «mờ dần rồi trồi lên». Cho chữ lộ ra bằng mép che, quét, gõ, đập – hoặc hiện tại chỗ.
10. Rung, nảy, chớp ở khắp nơi. Chỉ phong cách mạnh mới dùng, và chỉ ở đúng một khoảnh khắc.

Ảnh giữa chuyển động (`--mid`) chụp ở 0,7 giây – nhiều hiệu ứng chữ lúc đó đã xong. Muốn thấy chuyển động thật, trích khung
từ phim mẫu: `ffmpeg -i posters/_reel.mp4 -vf "fps=4,scale=216:384,tile=12x6" -frames:v 1 khung.jpg` rồi mở `khung.jpg`.

Xem thêm ở độ dài phim thật: ảnh mẫu chỉ giữ mỗi cảnh 3,6 giây; dựng một phim thử 30–40 giây (mục 6) rồi mới tin.

## 5. Những điều không được làm

- **Không bịa.** Chữ mẫu (tên người, giá, số điện thoại, tên dự án) chỉ nằm trong `look.json › scenes[].vars` để chụp ảnh
  mẫu. Trong tệp cảnh, giá trị mặc định của các biến đó để RỖNG – `film_check` từ chối phim nào để chữ mẫu lọt lên.
- **Không dùng tên thật** của công ty, dự án, người trong ảnh mẫu.
- **Ảnh và phông phải có giấy phép**: ảnh của bạn, hoặc ảnh tự do (Wikimedia Commons CC0 / CC BY / CC BY-SA) ghi nguồn trong
  `sample/SOURCES.txt`; phông OFL / Apache. Cắt bỏ tên thương hiệu, biển số, số điện thoại trong ảnh.
- **Không kiểu bản vẽ kỹ thuật** (lưới xanh, đường kích thước mảnh, thước) và không gạch màu ngắn phía trên nhãn.
- **Phụ đề phải đọc được ở mọi cảnh**: thứ nằm dưới vùng phụ đề (ảnh, mảng tối) có mặt từ khung đầu của cảnh; vùng phụ đề
  không chạm tiêu đề của cảnh.
- **Chỉ dựng qua `look.py` / `render.py`** – máy dựng một việc mỗi lúc.
- **Hình riêng của phong cách** (hoạ tiết, vân giấy) để trong `img/` và gọi từ `look.css`; đừng đặt `url(…)` trong `<style>` của
  từng cảnh – đường dẫn ở đó không được viết lại khi dựng.

**Tìm ảnh giấy phép tự do:** Wikimedia Commons là nguồn dễ nhất. Tìm theo từ khoá tiếng Anh, mở trang tệp để xem giấy phép và
tác giả, tải bằng `https://commons.wikimedia.org/wiki/Special:FilePath/<tên tệp>?width=1920`. Tải từng tấm, cách nhau vài giây
– gọi dồn dập sẽ bị từ chối (lỗi 429). Thu ảnh về cạnh dài ≤ 1920 px.

## 6. Thử bằng một phim thật

Tờ ảnh mẫu không cho thấy phụ đề, giọng đọc hay cảnh người nói trước camera. Trước khi dùng phong cách cho việc thật:
làm một phim 30–40 giây bằng nó (nói với agent như mọi video khác, thêm «dùng phong cách <id>»), xem cả phim, sửa những gì
chỉ lộ ra khi phim chạy – phụ đề đè chữ, cảnh dài bị đứng hình, hai cảnh liền nhau giống nhau.

## 7. Nói với agent thế nào

> Xây cho mình một phong cách Cutkit tên «Quán tôi» cho quán cà phê nhỏ. Đọc `looks/BUILD-A-STYLE.md` và `looks/README.md`
> rồi làm theo. Đề bài: thế giới đồ vật là bảng menu in chữ, hoá đơn giấy in từng dòng, thẻ tích điểm đóng dấu, ly giấy;
> nền trắng ngà, mực nâu cà phê, một màu nhấn xanh ô-liu `#6b7a3a`; phông tiêu đề «…», phông đọc «…»; khoảnh khắc chữ ký là
> hoá đơn chạy ra từng dòng; không được giống các phong cách đang có – mở tờ ảnh mẫu của chúng trước. Sau mỗi vòng chụp,
> mở ảnh ra nhìn và sửa; xong thì cho mình xem tờ ảnh mẫu và phim mẫu.

Mỗi lần xây xong một phong cách, ghi lại điều bạn rút ra (lỗi nào lặp lại, mẹo nào hiệu quả) vào cuối tệp này trong bản của
bạn – phong cách sau sẽ nhanh và đẹp hơn.
