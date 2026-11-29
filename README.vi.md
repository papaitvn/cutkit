<div align="center">

# Cutkit

[English](README.md) · **Tiếng Việt**

<!-- gen:badges -->
<img src="https://img.shields.io/badge/phong%20c%C3%A1ch-86+%20%C2%B7%2020%20free-c8411b?style=for-the-badge" alt="phong cách: 86+ · 20 free"> <img src="https://img.shields.io/badge/hi%E1%BB%87u%20%E1%BB%A9ng-59-2b6cb0?style=for-the-badge" alt="hiệu ứng: 59"> <img src="https://img.shields.io/badge/lu%E1%BA%ADt-75-1f7a4d?style=for-the-badge" alt="luật: 75"> <img src="https://img.shields.io/badge/python-3.10+-3776ab?style=for-the-badge" alt="python: 3.10+"> <img src="https://img.shields.io/badge/node-22+-3c873a?style=for-the-badge" alt="node: 22+">
<img src="https://img.shields.io/badge/gi%E1%BA%A5y%20ph%C3%A9p-Apache%202.0-555?style=for-the-badge" alt="giấy phép: Apache 2.0">
<!-- /gen:badges -->

**Từ một thư mục cảnh quay thành phim hoàn chỉnh – ngay trong trợ lý AI của bạn.**<br>
Dựng video tiếng Việt cùng Claude Code, Codex và Antigravity: lời dẫn, phụ đề, chuyển động và nhạc, trong một phong
cách làm riêng cho ngành của bạn.

<a href="https://cutkit.papait.net/vi/"><img src="docs/readme/hero-vi.jpg" alt="Cutkit" width="860"></a>

<!-- gen:stats -->
| <b>86+</b><br><sub>phong cách, còn thêm liên tục</sub> | <b>174</b><br><sub>biến thể</sub> | <b>1030</b><br><sub>cảnh dựng sẵn</sub> | <b>59</b><br><sub>hiệu ứng có tên</sub> | <b>339</b><br><sub>hiệu ứng riêng</sub> | <b>75</b><br><sub>luật</sub> | <b>16</b><br><sub>tệp kiến thức</sub> |
|---|---|---|---|---|---|---|
<!-- /gen:stats -->

[**Trang chủ**](https://cutkit.papait.net/vi/) · [Phong cách](#phong-cách) · [Hiệu ứng](#hiệu-ứng) · [Free và Studio](#bản-free-và-studio) ·
[Cài đặt](#cài-đặt) · [Tài liệu cho trợ lý](AGENTS.md)

<sub>tác giả **papait** · [@papaitvn](https://github.com/papaitvn) · dựng trên HyperFrames, GSAP và Remotion – [ghi nguồn](#ghi-nguồn-và-giấy-phép)</sub>

</div>

> **Cutkit Free** – lõi mở (Apache-2.0), dùng qua trợ lý AI. Cutkit Studio có thêm giao diện, trợ lý tự động, kinh nghiệm dựng theo ngành và thêm 38 phong cách, còn bổ sung thường xuyên – xem [Bản Free và Studio](#bản-free-và-studio).

## Không phải app dựng video bình thường

- 🤖 **Không cần cài thêm gì.** Cutkit nằm sẵn trong Claude Code, Codex hay Antigravity. Bạn nói muốn làm video gì, trợ lý lo phần dựng – nó chỉ hỏi vài câu như một người dựng phim giỏi vẫn hỏi: làm cho ai xem, chọn gu nào, giọng ai đọc.
- 🎨 **Ngành nào gu nấy.** Quán ăn ra thực đơn, tiệm tóc ra trang tạp chí, giải đấu ra màn hình game. Cả khung hình được thiết kế, không phải ảnh dán thêm chữ. Bạn xem ba kiểu khác hẳn nhau rồi giữ cái ưng mắt.
- 📏 **Nói một lần là nhớ.** Mỗi lần bạn góp ý, Cutkit ghi thành luật trong `RULES.md` và soát lại trước mọi lần xuất video. Lỗi cũ không có cửa quay lại.
- 👀 **Tự soi trước khi đưa.** Dựng xong, trợ lý tự mở từng khung ra xem: chữ có tràn, có chật, có khó đọc không. Sửa xong mới tới lượt bạn xem.
- 🇻🇳 **Tiếng Việt cho ra tiếng Việt.** Dấu không bị xén, số viết kiểu mình («1.250», «4,8 triệu»), giọng đọc nghe như người thật, phụ đề ngắt đúng chỗ ngắt ý.
- ✨ **Hiệu ứng hợp tông.** Chữ hiện, chuyển cảnh, gạch nhấn từ khoá… tự khoác màu và phông của phong cách đang dùng, chạy theo nhịp lời đọc.
- 🔒 **Tư liệu ở yên trên máy.** Cảnh quay, logo và thông tin khách được dựng ngay trên máy bạn, không bao giờ thành một phần của bộ công cụ.

## Bản Free và Studio

<!-- gen:compare -->
| | **Free** | **Studio** |
|---|:---:|:---:|
| Phong cách | 20 | 86, còn thêm liên tục |
| Cảnh dựng sẵn | 237 | 1030 |
| Hiệu ứng riêng (trong từng phong cách) | 74 | 339 |
| Hiệu ứng có tên, dùng cho mọi phong cách | 59 | 59 |
| Khối dựng (biểu đồ, khoá logo…) | 9 | 9 |
| Tiện ích dựng sẵn | ✅ | ✅ |
| Bộ luật | 75 (không kèm lý do) | 75 kèm lý do |
| Mẫu dựng: phong cách (9:16) + 2 Remotion (16:9) | ✅ | ✅ |
| Kinh nghiệm dựng theo ngành | — | ✅ |
| Ứng dụng Studio: giao diện, trợ lý tự động, làm thử 15 giây | — | ✅ |
| Giấy phép | Apache 2.0 | riêng |

Bản Free là lõi mở trên GitHub ([papaitvn/cutkit](https://github.com/papaitvn/cutkit)). Bản Free được yêu cầu một phong cách Studio sẽ báo rõ là cần nâng cấp.
<!-- /gen:compare -->

## Cutkit làm việc với trợ lý AI thế nào

Cutkit không phải ứng dụng để bấm. Trợ lý lập trình của bạn (Claude Code, Codex hoặc Antigravity) đọc hướng dẫn và bộ
luật của Cutkit, chạy các script, tự xem từng khung hình nó dựng, và chỉ hỏi bạn những gì cần người quyết: chọn phong
cách nào, giọng nào, storyboard đã đúng chưa.

```mermaid
sequenceDiagram
    actor Ban as Bạn
    participant Agent as Trợ lý AI (Claude Code · Codex · Antigravity)
    participant Cutkit as Script của Cutkit
    participant Engine as Bộ dựng hình
    Ban->>Agent: «Dựng short 45 giây từ ~/Videos/cong-trinh»
    Agent->>Agent: đọc SKILL.md · AGENTS.md · RULES.md
    Agent->>Cutkit: ingest.py – cắt cảnh, chép lời, tờ ảnh
    Agent->>Cutkit: look.py pick – phong cách hợp nhất + 2 cái khác hẳn
    Agent-->>Ban: storyboard + 3 tờ ảnh mẫu – bạn chọn
    Ban-->>Agent: lựa chọn / góp ý
    Agent->>Cutkit: kiểm lời · voice.py · words.py · phụ đề
    Agent->>Agent: viết film.json – mỗi câu một cảnh dựng sẵn
    Agent->>Cutkit: film_check.py – luật, tương phản, nhịp
    Cutkit->>Engine: build.py → HyperFrames (Remotion cho 16:9)
    Engine-->>Agent: khung hình + mp4
    Agent->>Cutkit: qa.py – trợ lý tự nhìn khung hình
    Agent-->>Ban: video hoàn chỉnh
    Ban-->>Agent: «đoạn đầu chậm quá»
    Agent->>Agent: sửa video và ghi thêm một luật vào RULES.md
```

## Kiến trúc

```mermaid
flowchart TB
    subgraph A["Lớp trợ lý"]
        direction LR
        SK["SKILL.md · AGENTS.md · llms.txt<br/>cách làm việc"]
        RU["RULES.md<br/>mỗi góp ý thành một luật"]
    end
    subgraph E["Lõi Cutkit – scripts/"]
        direction LR
        IN["ingest · brainstorm · search"]
        VO["kiểm lời · giọng · mốc chữ · phụ đề"]
        LK["look.py · film_check · validate"]
        RD["render · qa"]
    end
    subgraph K["Kho kiến thức"]
        KB["data/*.csv<br/>phong cách, câu mở, nhạc, nền tảng…"]
    end
    subgraph L["Phong cách – looks/"]
        direction LR
        ST["mỗi phong cách: look.json · scenes/*.html<br/>phông · ảnh mẫu"]
        KT["_kit: kit.js · phụ đề<br/>hiệu ứng có tên (fx/)"]
    end
    subgraph T["Mẫu dựng và bộ dựng"]
        direction LR
        HF["look-hf → HyperFrames<br/>(Chrome chạy ngầm + GSAP) · 9:16"]
        RM["doc-concrete-short · brand-film-wide<br/>→ Remotion · 16:9"]
    end
    subgraph W["Không gian làm việc – ~/Cutkit"]
        WK["work/&lt;video&gt;/ · brands/ · projects/ · .env.local"]
    end
    A --> E
    E --> K
    E --> L
    L --> HF
    E --> RM
    E <--> W
```

- **Phong cách** là một bộ chỉ đạo mỹ thuật trọn vẹn (màu, phông, chuyển động, chuyển cảnh, phụ đề) với 11–13 cảnh
  dựng sẵn phủ kín khung. Một phim là chuỗi các cảnh đó (`film.json`), mỗi câu một cảnh.
- **Hiệu ứng có tên** (`looks/_kit/fx`) – chữ hiện, chuyển cảnh, dấu nhấn từ khoá, ảnh hiện, vật đáp xuống – tự mặc
  màu và phông của phong cách đang dùng, gọi theo tên cho từng cảnh.
- **Cảnh quay, thương hiệu và video của bạn** nằm trong không gian làm việc, không bao giờ nằm trong bộ công cụ.

## Phong cách

Một phong cách là một bộ chỉ đạo mỹ thuật trọn vẹn – màu, phông, chuyển động, chuyển cảnh, phụ đề – với 11–13 cảnh
dựng sẵn phủ kín khung. Mỗi phong cách còn có hiệu ứng riêng – những chuyển động làm nên dấu ấn của nó.

<!-- gen:looks -->
86 phong cách và còn thêm liên tục – 20 có trong Cutkit Free, còn lại trong Cutkit Studio. Mỗi phong cách có thêm 2–3 biến thể (174 biến thể). Phong cách mới được cập nhật thường xuyên.

<table>
<tr>
<td align="center" width="33%"><img src="looks/tap-chi-sang/posters/bia.jpg" alt="Tạp chí sang" width="240"><br><b>Tạp chí sang</b><br><sub>bất động sản cao cấp, nội thất, nghỉ dưỡng</sub></td>
<td align="center" width="33%"><img src="looks/xep-hang/posters/mo-man.jpg" alt="Xếp hạng" width="240"><br><b>Xếp hạng</b><br><sub>Top N, bảng xếp hạng, so sánh nhiều lựa chọn</sub></td>
<td align="center" width="33%"><img src="looks/thiep-mung/posters/phong-bi.jpg" alt="Thiệp mừng" width="240"><br><b>Thiệp mừng</b><br><sub>Lời chúc, lời cảm ơn: khai trương, sinh nhật, 8/3, 20/10, 20/11, tri ân khách</sub></td>
</tr>
<tr>
<td align="center" width="33%"><img src="looks/dap-hop/posters/mo-bang.jpg" alt="Đập hộp" width="240"><br><b>Đập hộp</b><br><sub>Affiliate: đập hộp, mở hộp sản phẩm, trong hộp có gì</sub></td>
<td align="center" width="33%"><img src="looks/tiem-toc/posters/coc-xoay.jpg" alt="Tiệm tóc" width="240"><br><b>Tiệm tóc</b><br><sub>Tiệm cắt tóc nam, salon tóc, tiệm nail, tiệm xăm</sub></td>
<td align="center" width="33%"><img src="looks/trung-thu/posters/trang-len.jpg" alt="Trung thu" width="240"><br><b>Trung thu</b><br><sub>Trung thu: bánh trung thu, đèn lồng, quà biếu, sự kiện cho bé</sub></td>
</tr>
</table>

<p align="center"><a href="https://cutkit.papait.net/vi/looks"><b>Xem cả 86 phong cách →</b></a></p>

<details><summary><b>Danh sách đầy đủ</b> – 86</summary>

**Mọi chủ đề**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Gọn | `gon` | mọi ngành – khi chưa có phong cách riêng | **Free** |
| Giấy & mực | `giay-muc` | giải thích ý tưởng, mẹo công việc, giáo dục – không cần cảnh quay | Studio |
| Người kể chuyện | `nguoi-ke` | kênh cá nhân, chuyên gia, coach, nhà sáng lập nói trước camera | Studio |
| Bản tin | `ban-tin` | Thông báo, tin nhanh, bản tin nội bộ, tin ngành | Studio |
| Hỏi đáp | `hoi-dap` | Hỏi đáp, giải đáp thắc mắc, phỏng vấn, sai hay đúng | Studio |
| Xếp hạng | `xep-hang` | Top N, bảng xếp hạng, so sánh nhiều lựa chọn | **Free** |
| Số liệu | `so-lieu` | Câu chuyện bằng số liệu, báo cáo, tổng kết năm, «bạn có biết» | Studio |
| Công thức | `cong-thuc` | Dạy nấu ăn, làm bánh, pha chế, làm tại nhà | Studio |
| Trang sách | `trang-sach` | Sách, trích dẫn, bài học, tác giả, podcast, kênh đọc sách | Studio |
| Truyện tranh | `truyen-tranh` | Tiểu phẩm, tình huống vui, chuyện khách hàng, review nhẹ | Studio |
| Phim nhựa | `phim-nhua` | Vlog, một ngày của mình, kỷ niệm, hậu trường, tổng kết sự kiện | Studio |
| Thiệp mừng | `thiep-mung` | Lời chúc, lời cảm ơn: khai trương, sinh nhật, 8/3, 20/10, 20/11, tri ân khách | **Free** |

**Affiliate**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Đập hộp | `dap-hop` | Affiliate: đập hộp, mở hộp sản phẩm, trong hộp có gì | **Free** |
| Review thật | `review-that` | Affiliate: review thật, đánh giá ưu nhược điểm, có nên mua | Studio |
| Vấn đề – giải pháp | `van-de` | Affiliate: vấn đề – giải pháp, mẹo dùng sản phẩm trong đời thường | Studio |

**Lễ Tết & sale**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Tết | `tet` | chúc Tết và ưu đãi đầu năm, mọi ngành | Studio |
| Trung thu | `trung-thu` | Trung thu: bánh trung thu, đèn lồng, quà biếu, sự kiện cho bé | **Free** |
| Giáng sinh | `giang-sinh` | Giáng sinh và mùa lễ cuối năm, mọi ngành | Studio |
| Sale lớn | `sale-lon` | ngày siêu sale 11.11, 12.12, Black Friday, mọi cửa hàng | Studio |

**Ăn uống**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Chợ phố | `cho-pho` | ăn uống, cửa hàng, khuyến mãi | Studio |
| Tiệm nhỏ | `tiem-nho` | cà phê đặc sản, tiệm bánh, tiệm nhỏ có gu | **Free** |
| Bàn tiệc | `ban-tiec` | Nhà hàng, set menu, buffet, sảnh tiệc, đặt bàn | **Free** |
| Ngọt | `ngot` | Trà sữa, nước ép, kem, chè, tiệm đồ ngọt cho người trẻ | Studio |
| Nông sản | `nong-san` | đặc sản, nông trại, thực phẩm sạch | Studio |

**Làm đẹp & đời sống**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Dịu nhẹ | `diu-nhe` | làm đẹp, spa, sức khoẻ, mẹ và bé | Studio |
| Sàn diễn | `san-dien` | thời trang, phụ kiện, phong cách sống | Studio |
| Tiệm tóc | `tiem-toc` | Tiệm cắt tóc nam, salon tóc, tiệm nail, tiệm xăm | **Free** |
| Đường phố | `duong-pho` | Streetwear, giày sneaker, trượt ván, local brand cho người trẻ | Studio |
| Sân tập | `san-tap` | gym, yoga, thể thao, huấn luyện viên | **Free** |
| Mũi chỉ | `mui-chi` | Đồ thủ công, may thêu, gốm, hoa, lớp học làm tay | **Free** |
| Bé yêu | `be-yeu` | mẹ và bé, đồ chơi, hoạt động mầm non, quần áo trẻ em | Studio |
| Thú cưng | `thu-cung` | Pet shop, thú y, spa và khách sạn thú cưng, thức ăn chó mèo | Studio |

**Nhà cửa**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Tạp chí sang | `tap-chi-sang` | bất động sản cao cấp, nội thất, nghỉ dưỡng | **Free** |
| Căn hộ | `can-ho` | căn hộ chung cư: một loại căn, nhà mẫu, tiện ích, tiến độ | Studio |
| Nhà phố | `nha-pho` | môi giới, nhà phố, đất nền, nhà cho thuê | Studio |
| Bảng mẫu | `bang-mau` | Nội thất, sơn, sàn gỗ, rèm, trang trí nhà | **Free** |
| Công trường | `cong-truong` | xây dựng, nhà thầu, vật liệu, sửa nhà | Studio |

**Doanh nghiệp**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Vững chãi | `vung-chai` | giới thiệu công ty, tuyển dụng, sự kiện doanh nghiệp | Studio |
| Nét số | `net-so` | phần mềm, ứng dụng, tài chính | Studio |
| Hồ sơ | `ho-so` | Văn phòng luật, kế toán, thuế, công chứng, bảo hiểm, giấy phép | **Free** |
| Túi tiền | `tui-tien` | Tài chính cá nhân, tiết kiệm, chi tiêu, bảo hiểm cho gia đình | **Free** |
| Phòng khám | `phong-kham` | phòng khám, nha khoa, nhà thuốc | Studio |
| Lớp học | `lop-hoc` | trung tâm ngoại ngữ, khoá học, trường học | Studio |
| Nhà xưởng | `nha-xuong` | nhà máy, sản xuất, gia công OEM, kho vận, logistics, B2B công nghiệp | Studio |
| Điện máy | `dien-may` | điện thoại, điện máy, đồ gia dụng | Studio |
| Xe & máy | `xe-may` | ô tô, xe máy, garage, phụ tùng | Studio |

**Phong cách vẽ**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Màu nước | `mau-nuoc` | giải thích thiên nhiên, khoa học cho bé, kể chuyện nhẹ | **Free** |
| Bút sáp | `but-sap` | dạy bé thói quen tốt, chuyện cho thiếu nhi | **Free** |
| Một nét | `mot-net` | bài học cuộc sống, tục ngữ, hành trình | **Free** |
| Bảng trắng | `bang-trang` | video giải thích, bài giảng, sơ đồ quy trình | **Free** |
| Biểu tượng | `bieu-tuong` | giải thích bằng hình, an toàn, môi trường, số liệu đơn giản | **Free** |
| Sơn mài | `son-mai` | kể chuyện lịch sử, di sản, làng nghề | Studio |
| Tranh Đông Hồ | `dong-ho` | truyện dân gian, ca dao, phong tục | Studio |
| Múa rối nước | `roi-nuoc` | chuyện vui cho bé, hội làng, du lịch văn hoá | Studio |
| Ký hoạ phố | `ky-hoa` | dạo phố, kiến trúc, nhật ký đi đây đó | Studio |
| Kính hiển vi | `hien-vi` | sinh học, tế bào, khoa học cho học sinh | Studio |
| Sách pop-up | `sach-noi` | truyện thiếu nhi, khám phá, học từ mới | Studio |
| Sách tranh nhìn nghiêng | `sach-nghieng` | an toàn, kỹ năng sống, chuyện cho bé | Studio |
| Đèn giấy cắt lớp | `den-giay` | thiên nhiên, đại dương, hệ sinh thái | Studio |
| Cắt giấy đỏ | `cat-giay-do` | phong tục, sự tích, làng nghề | Studio |
| Giấy cắt dán | `cat-dan` | quê hương, tái chế, mốc lịch sử, kể chuyện | Studio |
| Đất nặn | `dat-nan` | khoa học vui, truyện ngụ ngôn, chuyện cho bé | Studio |
| Tranh in lụa | `in-lua` | pop-art, văn hoá đại chúng, lịch sử đồ vật | Studio |
| In riso | `riso` | bạn có biết, câu lạc bộ, tập san, giải thích | Studio |
| Màu phẳng | `pop` | giải thích vui cho học sinh, khái niệm mới | Studio |
| Hoạt hình thập niên 50 | `hoat-hinh-50` | lịch sử phát minh, kể chuyện vui, khoa học cổ điển | Studio |
| Đố vui sân khấu | `do-vui` | đố vui, câu đố, trắc nghiệm, thử tài | Studio |
| Nét rung | `net-run` | ghi chép bài học, mẹo ôn thi, sự thật thú vị | Studio |
| Phố thu nhỏ | `pho-nho` | một ngày thành phố, phố phường, tua nhanh | Studio |
| Một mạch | `mot-mach` | địa lý, hiện tượng tự nhiên, giới thiệu vùng đất | Studio |
| Tư liệu bàn đèn | `ban-den` | phim tư liệu, lịch sử, ảnh xưa | Studio |
| Đồ hoạ nhìn nghiêng | `nhin-nghieng` | quy trình sản xuất, năng lượng, số liệu | Studio |
| Mô hình trắng | `mo-hinh-trang` | quy hoạch, ý tưởng thiết kế, quy trình | Studio |
| Sa bàn | `sa-ban` | địa lý, diễn biến lịch sử, bản đồ, mô phỏng | Studio |
| Bản đồ tuyến | `tuyen-duong` | lộ trình, quy trình từng bước, mốc lịch sử | Studio |
| Bàn làm việc | `ban-lam-viec` | mẹo làm việc, hướng dẫn ứng dụng, lên kế hoạch | Studio |
| Chữ lớn | `chu-lon` | thuật ngữ, mốc lịch sử, thông tin rõ ràng | Studio |
| Tin nhanh chữ to | `tin-nhanh` | tóm tắt sự kiện, tin nóng, điểm tin nhanh | Studio |
| Trình chiếu tối | `trinh-chieu-toi` | bài nói, câu chuyện người sáng lập, công bố | Studio |

**Sự kiện & giải trí**

| Phong cách | id | Dành cho | Bản |
|---|---|---|---|
| Nhật ký đường xa | `nhat-ky` | du lịch, trải nghiệm, homestay, điểm đến | Studio |
| Ngày vui | `ngay-vui` | cưới hỏi, đính hôn, sự kiện, studio ảnh, tiệm hoa | **Free** |
| Sân khấu | `san-khau` | Hoà nhạc, show diễn, múa, lễ hội, công bố line-up, bán vé | Studio |
| Đèn neon | `den-neon` | Quán bar, nhạc sống, karaoke, phố ăn đêm, sự kiện về khuya | Studio |
| Pixel | `pixel` | Game, esports, streamer, đồ chơi công nghệ, giải thích vui | Studio |
| Ngày xưa | `ngay-xua` | Hoài niệm: quán cà phê xưa, tiệm đồ cũ, thương hiệu gia đình lâu năm, chuyện «hồi đó» | Studio |
| Chung tay | `chung-tay` | Từ thiện, chiến dịch cộng đồng, sự kiện trường và khu phố, gây quỹ | Studio |

</details>
<!-- /gen:looks -->

## Hiệu ứng

<!-- gen:fx -->
59 hiệu ứng có tên. Gọi theo tên cho từng cảnh; hiệu ứng tự mặc màu và phông của phong cách đang dùng.

<details><summary><b>Chữ hiện ra</b> – 24</summary>

| Hiệu ứng | id | Trông thế nào | Mức |
|---|---|---|---|
| Trồi lên từng dòng | `troi` | Mỗi dòng trượt lên từ sau một mép vô hình, chậm và êm. | nhẹ |
| Trồi lên từng chữ | `troi-tu` | Từng chữ một trượt lên nối nhau – nhịp nhanh hơn «từng dòng». | vừa |
| Quét mở từ trái | `quet` | Dòng chữ lộ dần từ trái sang phải như kéo một tấm che. | nhẹ |
| Hiện tại chỗ | `hien` | Chữ hiện dần ngay tại chỗ, không di chuyển – kín đáo nhất. | nhẹ |
| Giãn rồi khép | `gian` | Chữ hiện ra hơi giãn ngang rồi khép về đúng cỡ – trang trọng. | nhẹ |
| Gõ từng chữ | `go` | Từng ký tự hiện ra như đang gõ máy. | vừa |
| Rơi xuống từng nấc | `roi` | Mỗi dòng rơi xuống theo 4 nấc giật, kiểu stop-motion. | vừa |
| Khối màu quét | `khoi` | Một khối màu nhấn quét qua dòng, chữ lộ ra phía sau khối. | vừa |
| Lật từng dòng | `lat` | Mỗi dòng lật lên như bảng lật ở sân bay. | vừa |
| Sóng từng chữ cái | `song` | Từng chữ cái nhô lên nối nhau thành một làn sóng. | vừa |
| Giải mã chữ | `giai-ma` | Chữ cái nhảy loạn rồi «giải mã» dần về đúng chữ – hợp công nghệ, số liệu. | vừa |
| Bật nảy từng chữ | `bat` | Từng chữ bật ra có nảy – vui, trẻ. | mạnh |
| Đập xuống | `dap` | Mỗi dòng từ rất to đập xuống đúng cỡ, có rung nhẹ – nhấn mạnh. | mạnh |
| So le hai phía | `so-le` | Từng dòng lao ra từ sau mép, dòng từ trái dòng từ phải xen kẽ, vượt nhẹ rồi về đúng chỗ – không mờ. | vừa |
| Chữ chạy ngang | `chay-ngang` | Mỗi dòng thành một dải lặp lại chính nó, lao vào rồi phanh dần, dừng lại đúng chỗ với cụm chữ trọn vẹn; các bản lặp hai bên nhạt thành vệt – dòng xen kẽ chiều. | vừa |
| In xuống | `in-xuong` | Từng dòng hiện ngay tại chỗ như được ấn con dấu in: to hơn một chút rồi co về đúng cỡ, không nảy, không trượt. | nhẹ |
| Khối quét mở hộp | `khoi-hop` | Một khối màu nhấn quét qua từng dòng, chữ được cắt mở ngay sau khối, rồi khối rút đi về phía bên kia. | vừa |
| Viết tay | `viet-tay` | Từng dòng lộ dần từ trái sang như ngòi bút đi qua, dòng dài viết lâu hơn, dòng này xong mới tới dòng sau. | nhẹ |
| Mở từ giữa | `mo-giua` | Từng dòng mở ra từ chính giữa, chữ lớn dần cùng nhịp và nảy nhẹ; hai vạch màu nhấn bật ra hai mép dòng rồi thu lại. | vừa |
| Từ đầu phóng to | `tu-dau` | Từ đầu tiên hiện thật to giữa khung một nhịp, rồi thu về đúng chỗ trong câu trong khi các từ còn lại đẩy vào từ bên phải – mở màn mạnh. | mạnh |
| Thu về làm nhãn | `thu-nhan` | Nhãn của cảnh hiện to như một tiêu đề giữa khung, đứng một nhịp rồi thu nhỏ bay về góc nhãn; nội dung chính của cảnh hiện ra sau đó. | nhẹ |
| Cuộn đổi từ | `cuon-tu` | Câu đứng yên, một ô từ cuộn dọc qua vài từ thay thế rồi dừng ở từ nhấn của câu, đúng màu nhấn; ô tự co giãn theo từng từ. Từ thay thế ghi trong biến fxAlt («tốt|hời»). | vừa |
| Gõ sai rồi sửa | `go-sua` | Câu được gõ từng chữ; tới từ nhấn thì gõ một chữ nhạt hơn, con trỏ nháy, xoá đi rồi gõ nhanh chữ mạnh hơn. Chữ gõ trước ghi trong biến fxAlt. | vừa |
| Số cuộn | `cuon-so` | Mỗi chữ số là một dải 0–9 cuộn tới số đích như công tơ mét, các cột lệch nhịp; dấu chấm, dấu phẩy kiểu Việt («1.250», «4,8») đứng yên. Mọi số trong chữ chính của cảnh cuộn, phần chữ còn lại trồi lên. | vừa |

</details>

<details><summary><b>Chuyển cảnh</b> – 18</summary>

| Hiệu ứng | id | Trông thế nào | Mức |
|---|---|---|---|
| Cắt thẳng | `cut` | Đổi cảnh tức thì. | nhẹ |
| Hoà tan | `dissolve` | Cảnh mới hiện dần đè lên cảnh cũ. | nhẹ |
| Kéo lên | `wipe-up` | Cảnh mới mở từ dưới lên. | nhẹ |
| Kéo xuống | `wipe-down` | Cảnh mới mở từ trên xuống. | nhẹ |
| Kéo sang trái | `wipe-left` | Cảnh mới mở từ phải sang trái. | vừa |
| Kéo sang phải | `wipe-right` | Cảnh mới mở từ trái sang phải. | vừa |
| Mở rèm | `wipe-center-x` | Cảnh mới mở từ giữa ra hai bên. | nhẹ |
| Mở ngang | `wipe-center-y` | Cảnh mới mở từ giữa ra trên và dưới. | nhẹ |
| Mở tròn | `iris` | Cảnh mới mở ra từ một vòng tròn giữa khung. | vừa |
| Trượt lên | `slide-up` | Cảnh mới trượt từ dưới lên che cảnh cũ. | vừa |
| Trượt ngang | `slide-left` | Cảnh mới trượt từ phải sang che cảnh cũ. | vừa |
| Phóng vào | `zoom` | Cảnh mới từ to thu về đúng cỡ. | mạnh |
| Chớp sáng | `flash` | Một chớp trắng ở đường cắt. | mạnh |
| Dải màu quét | `dai-mau` | Một tấm màu nhấn có mép màu mực quét từ trái phủ kín khung; cảnh mới bật ra dưới nó và lộ dần sau lưng tấm khi tấm đi tiếp sang phải. | vừa |
| Khép cửa | `khep-cua` | Hai cánh màu nhấn có nẹp màu mực khép lại ở giữa khung, cảnh đổi sau cánh cửa, rồi hai cánh mở ra hai bên. | vừa |
| Lá sách | `la-sach` | Tám lá ngang màu nhấn lật từ cạnh về phẳng nối nhau từ trên xuống như cửa lá sách đóng lại, cảnh đổi sau lá, rồi các lá lật tiếp và biến mất. | vừa |
| Quét có thanh dẫn | `quet-thanh` | Cảnh mới mở từ dưới lên, một thanh màu nhấn có vạch mực chạy ngay trên mép đang mở. | nhẹ |
| Xuyên qua chữ | `xuyen-chu` | Một chữ to, đậm là cửa sổ nhìn vào cảnh mới; khung lao thẳng vào một nét của chữ cho tới khi cảnh mới phủ kín khung. Từ quá dài thì chỉ dùng chữ cái đầu; không có chữ thì mở tròn. | mạnh |

</details>

<details><summary><b>Dấu nhấn trên từ khoá</b> – 5</summary>

| Hiệu ứng | id | Trông thế nào | Mức |
|---|---|---|---|
| Bút dạ quang | `but-da` | Một vệt màu nhấn quét trái sang phải sau từ *nhấn*, đúng lúc từ đó được đọc – chữ trên vệt đổi màu cho dễ đọc. | nhẹ |
| Gạch chân | `gach-chan` | Một nét bút tay tự vẽ dưới từ *nhấn*, cuối nét hất lên như nhấc ngòi. | nhẹ |
| Khoanh tròn | `khoanh` | Một vòng tay hơi nghiêng, hơn một vòng, tự vẽ quanh từ *nhấn*. | vừa |
| Gạch bỏ | `gach-sua` | Một nét gạch ngang tự vẽ qua từ *nhấn* rồi từ đó nhạt đi – cho chữ cũ, giá cũ, điều sai được sửa. | nhẹ |
| Mũi tên chỉ vào | `mui-ten` | Một mũi tên vẽ tay tự vẽ từ chỗ trống bên cạnh, chỉ thẳng vào từ *nhấn*. | vừa |

</details>

<details><summary><b>Ảnh hiện vào</b> – 7</summary>

| Hiệu ứng | id | Trông thế nào | Mức |
|---|---|---|---|
| Khối che rồi mở | `che-mo` | Một tấm màu nhấn phủ qua ô ảnh rồi rút đi, ảnh lộ ra sau tấm. Ảnh nằm dưới chữ thì tấm che thành một dải dày quét qua – ảnh chưa bao giờ biến mất dưới chữ. | nhẹ |
| Ảnh chờ rồi sáng | `sang-len` | Ảnh có mặt từ đầu cảnh dưới một lớp tối, nhạt màu; tới lúc được nhắc thì «bật đèn» – sáng lên, đủ màu, một vệt sáng mềm lướt qua. | nhẹ |
| Mở tròn | `mo-tron` | Ảnh mở ra bằng một vòng tròn nở từ tâm khung (mặt người, chi tiết đắt), vành màu nhấn bám mép rồi tan. | nhẹ |
| Ảnh lướt vào | `anh-luot` | Cửa sổ ảnh mở từ một phía, ảnh bên trong lướt theo chậm hơn khung (thị sai nhẹ) rồi dừng êm; một thanh màu nhấn mảnh dẫn mép. | nhẹ |
| Trước / sau | `truoc-sau` | Ảnh «trước» (mặc định chính ảnh đó, xám tối) phủ ô; một đường nối màu nhấn có nút kéo trượt vào và dừng ở giữa – nửa trước, nửa sau. | nhẹ |
| Xếp chồng rồi xoè | `xep-chong` | 3–9 ảnh rơi lần lượt xuống một chồng, mỗi lần chạm cả chồng lún xuống một nhịp; rồi chia về đúng ô của cảnh (hoặc xoè quạt khi các ô chồng lên nhau) và một tấm được kéo ra trước, các tấm khác tối đi. | vừa |
| Nhảy gần ba nấc | `nhay-gan` | Ảnh nhảy gần ba nấc về đúng tâm khung (1 → 1,35 → 1,8), mỗi nấc một nhịp, không trượt – giữa các nấc trôi rất chậm. Có thể chớp sáng mỗi nấc. | mạnh |

</details>

<details><summary><b>Vật đáp xuống</b> – 5</summary>

| Hiệu ứng | id | Trông thế nào | Mức |
|---|---|---|---|
| Đóng dấu | `dong-dau` | Con dấu / tem từ trên không ép xuống, xoắn về góc nghỉ, mực đậm hẳn đúng lúc chạm rồi lún một nhịp nhỏ – không nảy, không rung. | vừa |
| Dán nhãn / thẻ treo | `dan-nhan` | Nhãn dán áp xuống từ một góc rồi nằm phẳng; hoặc (treo) thẻ hạ xuống trên dây và đung đưa tắt dần về yên. | nhẹ |
| Ghim lên | `ghim` | Một cây ghim (màu nhấn của phong cách) ấn xuống tấm ảnh / thẻ, bóng tụ lại đúng lúc chạm, tấm ảnh khẽ nhún một lần. Có kiểu ghim bản đồ rơi đúng một điểm. | vừa |
| Ném ảnh lên bàn | `nem-anh` | Tấm ảnh bay vào từ một phía, xoay và nằm xuống hơi nghiêng; bóng đổ từ xa sát lại lúc chạm mặt. Nhiều tấm thì chia như chia bài, luân phiên hai bên. | vừa |
| Trượt vào | `truot-vao` | Khối (thẻ, dải chữ, ô ảnh) trượt vào từ ngoài mép khung và dừng hẳn – không mờ. Có thể nghiêng lúc đến; kiểu «phanh» chạy quá đích vài px rồi lùi về (mạnh). | nhẹ |

</details>

Khối dựng cho phong cách: Đếm số · Vòng lấp đầy · Cột mọc · Đường vẽ dần · Trục mốc · Ô sáng dần · Thanh theo giá trị · Khoá logo · Mở phim xuyên qua chữ.
<!-- /gen:fx -->

## Tiện ích dựng sẵn

Những việc thầm lặng phong cách nào cũng cần, viết một lần dùng chung: co chữ vừa khung (xuống dòng trước khi thu
nhỏ), co một dòng, chờ phông tải xong, đọc và đếm số theo kiểu Việt, tách danh sách và mốc thời gian, ngẫu nhiên cố
định, sinh tông màu và kiểm tương phản từ một màu nhấn, tạo phần tử an toàn. Phong cách mới gọi thẳng, không chép lại.

## Bộ luật

<!-- gen:rules -->
75 luật đang dùng trong `RULES.md`. Mỗi góp ý thành một luật; `film_check`, `validate` và `qa` kiểm tra trước và sau khi dựng, nên một góp ý không bao giờ phải nói lần hai.

| Nhóm | Số luật |
|---|---:|
| Giọng đọc & lời dẫn | 7 |
| Phụ đề | 4 |
| Hình ảnh & phong cách | 13 |
| Câu chuyện & nhịp | 10 |
| Kịch bản & lời dẫn | 8 |
| Âm thanh | 4 |
| Nội dung & dữ liệu | 4 |
| Cảnh quay (kỹ thuật) | 1 |
| Thư viện, mẫu & demo | 4 |
| Phong cách theo ngành | 7 |
| Kiểm tra trước khi giao | 3 |
| Hiệu năng máy | 1 |
| Studio & làm quen | 9 |
<!-- /gen:rules -->

## Cần cài trước
Node ≥ 22, Python ≥ 3.10, ffmpeg/ffprobe, Chrome hoặc Chromium, git. Khóa ElevenLabs (không bắt buộc) để có giọng đọc và chép lời.

Đây là **Cutkit Free** (giấy phép Apache-2.0), dùng qua trợ lý AI, không có giao diện. Giao diện Cutkit Studio, trợ lý tự động và kinh nghiệm dựng theo ngành có ở Cutkit Pro.

## Cài đặt
Tài liệu chính viết cho trợ lý AI (`AGENTS.md`, `SKILL.md`, `llms.txt`); phần này chỉ để người cài. Dùng được với
Claude Code, Codex và Antigravity.

```bash
# Claude Code (plugin)
claude plugin marketplace add papaitvn/cutkit
claude plugin install cutkit@cutkit

# Mọi trợ lý: clone, cài, tự liên kết skill
git clone https://github.com/papaitvn/cutkit.git ~/Workspace/cutkit   # not ~/cutkit: on macOS that is the same folder as the workspace ~/Cutkit
bash ~/Workspace/cutkit/scripts/setup.sh      # thêm --with-media để tải video demo
```

Cài dạng plugin thì mở Claude Code và nói *"cài đặt cutkit"*; mỗi lần cập nhật plugin thì chạy lại bước này.

## Không gian làm việc
Video và thương hiệu khách **không** nằm trong bộ công cụ mà ở `~/Cutkit` (đổi bằng biến `CUTKIT_HOME`):
`~/Cutkit/work/<video>/`, `~/Cutkit/brands/<khách>/`, khóa API trong `~/Cutkit/.env.local`.

## Dùng thử
Mở Claude Code ở thư mục bất kỳ và nói một câu, ví dụ:
*"Dùng cutkit dựng short 45 giây từ thư mục ~/Videos/cong-trinh, thương hiệu _demo"*.
Claude quét cảnh, đưa storyboard cho bạn duyệt, viết lời, cho nghe thử giọng, dựng, tự kiểm tra rồi mở video.
Chỗ nào chưa ưng thì nói thẳng: Claude sửa và ghi thành luật trong `RULES.md`.

## Giấy phép Remotion
Hai mẫu `doc-concrete-short` và `brand-film-wide` dùng Remotion: **công ty trên 3 người cần mua giấy phép công ty
của Remotion** khi dùng thương mại. Các mẫu HyperFrames (`*-hf`) thì không cần.

## Ghi nguồn và giấy phép

Cutkit Free theo giấy phép Apache 2.0 (xem `LICENSE` và `NOTICE`). Cutkit dựng trên
[gl-transitions](https://github.com/gl-transitions/gl-transitions) (MIT, chỉ tham khảo ý tưởng),
[HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0), GSAP (giấy phép tiêu chuẩn),
[Remotion](https://www.remotion.dev) (Remotion License), phông chữ SIL OFL, ảnh và clip CC0 / CC BY 4.0 từ
Wikimedia Commons. Chi tiết: `THIRD_PARTY_NOTICES.md`, `licenses/`, `data/SOURCES.md`, `demo-assets/stock/LICENSES.md`.
