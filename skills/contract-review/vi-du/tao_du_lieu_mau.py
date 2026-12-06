# -*- coding: utf-8 -*-
"""Tạo lại dữ liệu mẫu của skill (hợp đồng giả hoàn toàn). Người dùng KHÔNG cần chạy tệp này: các tệp đã có sẵn.

  python vi-du/tao_du_lieu_mau.py            tạo mọi tệp .docx (cần python-docx)
  python vi-du/tao_du_lieu_mau.py --pdf      tạo thêm PDF có lớp chữ (cần LibreOffice) và PDF ảnh quét, ảnh chụp (cần pypdfium2, pillow)

Mọi tên công ty, người, mã số thuế, số tiền đều là bịa.
"""
import sys
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import datetime
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

RA = Path(__file__).resolve().parent

# ---------------------------------------------------------------- hợp đồng dịch vụ, ba bản
BANG_GOC = [
    ["Hạng mục", "Số lượng mỗi tháng", "Đơn giá (đồng)", "Thành tiền (đồng)"],
    ["Bài viết nội dung", "12", "400.000", "4.800.000"],
    ["Bài đăng mạng xã hội", "20", "150.000", "3.000.000"],
    ["Báo cáo tháng", "1", "1.000.000", "1.000.000"],
    ["Cộng mỗi tháng (chưa gồm VAT)", "", "", "8.800.000"],
]

V0 = [
    ("tieude", "t", "HỢP ĐỒNG DỊCH VỤ QUẢN TRỊ NỘI DUNG"),
    ("so", "c", "Số: 12/2026/HĐDV"),
    ("mo", "p", "Hôm nay, ngày 02 tháng 11 năm 2026, tại Hà Nội, hai bên gồm:"),
    ("a1", "p", "BÊN A (BÊN THUÊ): CÔNG TY TNHH GIẢI PHÁP SAO MAI"),
    ("a2", "p", "Địa chỉ: Số 10 đường Mẫu, phường Thử, thành phố Giả. Mã số thuế: 0000000001."),
    ("a3", "p", "Người đại diện: Ông Nguyễn Văn Mẫu, chức vụ Giám đốc."),
    ("b1", "p", "BÊN B (BÊN LÀM): CÔNG TY CỔ PHẦN TRUYỀN THÔNG BÌNH AN"),
    ("b2", "p", "Địa chỉ: Số 20 đường Thử, phường Mẫu, thành phố Giả. Mã số thuế: 0000000002."),
    ("b3", "p", "Người đại diện: Bà Trần Thị Thử, chức vụ Giám đốc."),
    ("b4", "p", "Hai bên thống nhất ký hợp đồng với các điều khoản sau."),
    ("d1h", "h", "Điều 1. Phạm vi công việc"),
    ("d1_1", "p", "1.1. Bên B thực hiện các hạng mục sau cho trang web và kênh mạng xã hội của Bên A: viết 12 bài nội dung mỗi tháng; đăng và theo dõi 20 bài mạng xã hội mỗi tháng; lập báo cáo kết quả mỗi tháng một lần."),
    ("d1_2", "p", "1.2. Các việc không thuộc hợp đồng này gồm chụp ảnh sản phẩm, quay video và chạy quảng cáo trả tiền. Khi cần, hai bên lập phụ lục riêng."),
    ("d2h", "h", "Điều 2. Bàn giao và nghiệm thu"),
    ("d2_1", "p", "2.1. Bên B bàn giao bài viết dưới dạng tệp văn bản trước ngày 25 hằng tháng."),
    ("d2_2", "p", "2.2. Bên A có 05 ngày làm việc kể từ ngày nhận để phản hồi. Quá thời hạn này mà Bên A không phản hồi thì sản phẩm được coi là đã nghiệm thu."),
    ("d2_3", "p", "2.3. Mỗi bài được chỉnh sửa tối đa 02 lần miễn phí; các lần sau tính phí theo báo giá."),
    ("d3h", "h", "Điều 3. Giá trị hợp đồng và thanh toán"),
    ("d3_1", "p", "3.1. Giá dịch vụ mỗi tháng như bảng dưới đây."),
    ("d3_bang", "b", BANG_GOC),
    ("d3_2", "p", "3.2. Bên A tạm ứng 50% giá trị tháng đầu tiên trong vòng 03 ngày kể từ ngày ký; phần còn lại thanh toán trong vòng 10 ngày kể từ ngày nghiệm thu mỗi tháng."),
    ("d4h", "h", "Điều 4. Phạt vi phạm và bồi thường"),
    ("d4_1", "p", "4.1. Bên nào chậm thực hiện nghĩa vụ thì chịu phạt 0,05% giá trị phần nghĩa vụ chậm cho mỗi ngày, tối đa 8% giá trị phần nghĩa vụ đó."),
    ("d4_2", "p", "4.2. Bên vi phạm bồi thường thiệt hại thực tế có chứng cứ cho bên kia."),
    ("d5h", "h", "Điều 5. Cam kết về kết quả"),
    ("d5_1", "p", "5.1. Bên B không cam kết kết quả cụ thể về thứ hạng tìm kiếm hay lưu lượng truy cập, vì các kết quả này phụ thuộc yếu tố ngoài tầm kiểm soát của Bên B."),
    ("d5_2", "p", "5.2. Các con số kỳ vọng được ghi trong kế hoạch làm việc, không phải nghĩa vụ của hợp đồng này."),
    ("d6h", "h", "Điều 6. Thời hạn và chấm dứt"),
    ("d6_1", "p", "6.1. Hợp đồng có hiệu lực 12 tháng kể từ ngày ký."),
    ("d6_2", "p", "6.2. Mỗi bên được chấm dứt hợp đồng khi bên kia vi phạm nghiêm trọng, sau khi báo bằng văn bản trước 15 ngày."),
    ("d7h", "h", "Điều 7. Quyền sở hữu sản phẩm"),
    ("d7_1", "p", "Quyền sở hữu sản phẩm thuộc Bên A sau khi Bên A thanh toán đủ phần giá trị tương ứng. Bên B được giới thiệu dự án trong hồ sơ năng lực."),
    ("d8h", "h", "Điều 8. Bảo mật"),
    ("d8_1", "p", "Hai bên cùng giữ bí mật thông tin do bên kia cung cấp trong thời gian hợp đồng và 02 năm sau khi kết thúc."),
    ("d9h", "h", "Điều 9. Giải quyết tranh chấp"),
    ("d9_1", "p", "Hai bên thương lượng trong 30 ngày; nếu không được thì đưa ra Tòa án nơi bị đơn có trụ sở."),
    ("d10h", "h", "Điều 10. Điều khoản chung"),
    ("d10_1", "p", "Hợp đồng lập thành 02 bản có giá trị như nhau, mỗi bên giữ một bản."),
    ("ky", "k", "ĐẠI DIỆN BÊN A|ĐẠI DIỆN BÊN B"),
]


def bang_sua(sua):
    b = [list(r) for r in BANG_GOC]
    for (i, j), v in sua.items():
        b[i][j] = v
    return b


# lần 1 (khách sửa): nhiều chỗ bất lợi cho Bên B
SUA1 = {
    "d2_2": "2.2. Bên A có 30 ngày làm việc kể từ ngày nhận để phản hồi. Sản phẩm chỉ được coi là đã nghiệm thu khi hai bên ký biên bản nghiệm thu.",
    "d2_3": "2.3. Mỗi bài được chỉnh sửa không giới hạn số lần cho đến khi Bên A hài lòng.",
    "d3_bang": bang_sua({(1, 2): "350.000", (1, 3): "4.200.000", (4, 3): "8.200.000"}),
    "d3_2": "3.2. Bên A thanh toán một lần sau nghiệm thu, trong vòng 45 ngày kể từ ngày nhận hóa đơn hợp lệ. Không có tạm ứng.",
    "d4_1": "4.1. Bên B chịu phạt 20% giá trị hợp đồng và bồi thường toàn bộ thiệt hại cho Bên A khi chậm thực hiện nghĩa vụ.",
    "d4_2": None,
    "d5_1": None,
    "d6_1": "6.1. Hợp đồng có hiệu lực 12 tháng kể từ ngày ký và tự động gia hạn thêm 6 tháng nếu Bên A không thông báo khác.",
    "d6_2": "6.2. Bên A được đơn phương chấm dứt hợp đồng bất kỳ lúc nào mà không phải bồi thường.",
    "d7_1": "Quyền sở hữu sản phẩm thuộc Bên A kể từ khi sản phẩm được tạo ra. Bên B không được dùng lại hoặc giới thiệu sản phẩm này.",
    "d8_1": "Bên B giữ bí mật thông tin của Bên A, không giới hạn thời gian.",
    "d9_1": "Mọi tranh chấp do Tòa án nơi Bên A có trụ sở giải quyết.",
}
THEM1 = {"d5_2": [("d5_3", "p", "5.3. Bên B cam kết từ khóa chính đạt top 3 trên Google trong vòng 3 tháng và lưu lượng truy cập tăng tối thiểu 50%.")]}

# lần 2 (khách sửa sau khi mình phản hồi): trả lại một số, sửa tiếp một số
SUA2 = {
    "d2_2": "2.2. Bên A có 10 ngày làm việc kể từ ngày nhận để phản hồi. Quá thời hạn này mà Bên A không phản hồi thì sản phẩm được coi là đã nghiệm thu.",
    "d2_3": "2.3. Mỗi bài được chỉnh sửa tối đa 05 lần miễn phí.",
    "d3_bang": bang_sua({(1, 2): "350.000", (1, 3): "4.200.000", (2, 2): "120.000", (2, 3): "2.400.000", (4, 3): "7.600.000"}),
    "d3_2": "(trả về như bản gốc, gán trong tinh_v2)",
    "d4_1": "4.1. Bên B chịu phạt 10% giá trị phần nghĩa vụ chậm và bồi thường thiệt hại thực tế có chứng cứ cho Bên A.",
    "d5_3": None,
    "d6_1": "6.1. Hợp đồng có hiệu lực 12 tháng kể từ ngày ký và tự động gia hạn thêm 3 tháng nếu Bên A không thông báo khác.",
}
THEM2 = {
    "d4_1": [("d4_2", "p", "4.2. Bên vi phạm bồi thường thiệt hại thực tế có chứng cứ cho bên kia.")],
    "d5h": [("d5_1", "p", "5.1. Bên B không cam kết kết quả cụ thể về thứ hạng tìm kiếm hay lưu lượng truy cập, vì các kết quả này phụ thuộc yếu tố ngoài tầm kiểm soát của Bên B.")],
    "d10_1": [("d11h", "h", "Điều 11. Giao thầu phụ"), ("d11_1", "p", "Bên B không được giao việc cho thầu phụ nếu chưa được Bên A đồng ý bằng văn bản.")],
}


def ap_dung(goc, sua, them):
    out = []
    for k, kind, nd in goc:
        if k in sua:
            if sua[k] is None:
                pass
            else:
                out.append((k, kind, sua[k]))
        else:
            out.append((k, kind, nd))
        for item in them.get(k, []):
            out.append(item)
    return out


def tinh_v1():
    return ap_dung(V0, SUA1, THEM1)


def tinh_v2():
    v1 = tinh_v1()
    # lần 2 sửa tiếp trên bản lần 1 (khóa d3_2 trở về như bản gốc)
    sua = dict(SUA2)
    sua["d3_2"] = dict((k, nd) for k, _, nd in V0)["d3_2"]
    return ap_dung(v1, sua, THEM2)


# ---------------------------------------------------------------- bốn hợp đồng ngắn ở các loại khác
def hd_mua_ban():
    return [
        ("tieude", "t", "HỢP ĐỒNG MUA BÁN HÀNG HÓA"),
        ("so", "c", "Số: 05/2026/HĐMB"),
        ("p", "p", "Ngày 05 tháng 11 năm 2026. Bên bán: CÔNG TY TNHH THỰC PHẨM NẮNG MAI (mã số thuế 0000000003). Bên mua: CÔNG TY CỔ PHẦN BÁN LẺ TÂN PHÚ (mã số thuế 0000000004). Người đại diện ký: Ông Lê Văn Thử, chức vụ Giám đốc."),
        ("h1", "h", "Điều 1. Hàng hóa"),
        ("p", "p", "Bên bán bán và Bên mua mua 2.000 thùng nước ép trái cây loại 24 chai, đơn giá 180.000 đồng (Một trăm tám mươi nghìn đồng) một thùng, đã gồm thuế giá trị gia tăng."),
        ("h2", "h", "Điều 2. Giao hàng"),
        ("p", "p", "Bên bán giao hàng tại kho Bên mua trong vòng 10 ngày kể từ ngày ký. Chi phí vận chuyển do Bên bán chịu. Hàng hỏng trên đường do Bên bán chịu."),
        ("h3", "h", "Điều 3. Thanh toán"),
        ("p", "p", "Bên mua đặt cọc 20% giá trị hợp đồng ngay khi ký. Tiền cọc không hoàn lại trong mọi trường hợp nếu Bên mua hủy đơn. Phần còn lại thanh toán trong vòng 60 ngày kể từ ngày giao hàng."),
        ("h4", "h", "Điều 4. Kiểm hàng"),
        ("p", "p", "Bên mua kiểm hàng khi nhận. Nếu Bên mua không khiếu nại bằng văn bản trong vòng 24 giờ thì hàng được coi như đã chấp nhận."),
        ("h5", "h", "Điều 5. Phạt chậm"),
        ("p", "p", "Bên bán giao hàng chậm bị phạt 2% giá trị hợp đồng cho mỗi ngày chậm."),
        ("h6", "h", "Điều 6. Hóa đơn"),
        ("p", "p", "Bên bán xuất hóa đơn khi giao hàng và gửi kèm biên bản giao nhận."),
        ("ky", "k", "ĐẠI DIỆN BÊN BÁN|ĐẠI DIỆN BÊN MUA"),
    ]


def hd_thue_nha():
    return [
        ("tieude", "t", "HỢP ĐỒNG THUÊ VĂN PHÒNG"),
        ("so", "c", "Số: 03/2026/HĐT"),
        ("p", "p", "Ngày 01 tháng 11 năm 2026. Bên cho thuê (Bên A): Bà Phạm Thị Mẫu. Bên thuê (Bên B): CÔNG TY TNHH PHẦN MỀM LAM SƠN (mã số thuế 0000000005), người đại diện Ông Đỗ Văn Thử, chức vụ Giám đốc."),
        ("h1", "h", "Điều 1. Tài sản thuê"),
        ("p", "p", "Bên A cho Bên B thuê tầng 3 nhà số 15 đường Thử, thành phố Giả, diện tích 80 mét vuông, để làm văn phòng. Bên A có giấy chứng nhận quyền sử dụng đất và quyền sở hữu nhà ở."),
        ("h2", "h", "Điều 2. Giá thuê"),
        ("p", "p", "Giá thuê 30.000.000 đồng mỗi tháng, trả vào ngày 05 hằng tháng. Bên A có quyền điều chỉnh giá thuê bất kỳ lúc nào khi giá thị trường thay đổi."),
        ("h3", "h", "Điều 3. Tiền cọc"),
        ("p", "p", "Bên B đặt cọc 02 tháng tiền thuê. Tiền cọc không được hoàn lại nếu Bên B trả nhà trước hạn."),
        ("h4", "h", "Điều 4. Thời hạn"),
        ("p", "p", "Thời hạn thuê 24 tháng. Hợp đồng tự động gia hạn thêm 12 tháng nếu hai bên không có ý kiến khác."),
        ("h5", "h", "Điều 5. Chấm dứt"),
        ("p", "p", "Bên A có quyền đơn phương chấm dứt hợp đồng bất kỳ lúc nào, báo trước 07 ngày. Bên B muốn chấm dứt phải báo trước 90 ngày."),
        ("h6", "h", "Điều 6. Quyền vào nhà"),
        ("p", "p", "Bên A được vào kiểm tra văn phòng bất kỳ lúc nào."),
        ("h7", "h", "Điều 7. Chi phí khác"),
        ("p", "p", "Bên B tự trả tiền điện, nước theo đồng hồ và phí quản lý tòa nhà."),
        ("ky", "k", "ĐẠI DIỆN BÊN A|ĐẠI DIỆN BÊN B"),
    ]


def hd_lao_dong():
    return [
        ("tieude", "t", "HỢP ĐỒNG LAO ĐỘNG"),
        ("so", "c", "Số: 21/2026/HĐLĐ"),
        ("p", "p", "Ngày 03 tháng 11 năm 2026. Người sử dụng lao động: CÔNG TY CỔ PHẦN GIAO VẬN HẢI ÂU (mã số thuế 0000000006), do Bà Võ Thị Mẫu, chức vụ Giám đốc, đại diện. Người lao động: Ông Bùi Văn Thử."),
        ("h1", "h", "Điều 1. Công việc"),
        ("p", "p", "Người lao động làm công việc nhân viên điều phối và các công việc khác theo phân công của công ty, tại trụ sở hoặc nơi công ty chỉ định."),
        ("h2", "h", "Điều 2. Thời hạn"),
        ("p", "p", "Hợp đồng xác định thời hạn 12 tháng, thử việc 60 ngày với mức lương bằng 70% lương chính thức."),
        ("h3", "h", "Điều 3. Lương"),
        ("p", "p", "Lương 15.000.000 đồng mỗi tháng. Thưởng do công ty quyết định tùy kết quả kinh doanh."),
        ("h4", "h", "Điều 4. Kỷ luật và bồi thường"),
        ("p", "p", "Khi người lao động làm hỏng tài sản, công ty được khấu trừ trực tiếp vào lương, không giới hạn mức."),
        ("h5", "h", "Điều 5. Đào tạo"),
        ("p", "p", "Nếu nghỉ việc trong vòng 24 tháng sau khóa đào tạo do công ty tổ chức, người lao động hoàn trả toàn bộ chi phí đào tạo."),
        ("h6", "h", "Điều 6. Chấm dứt"),
        ("p", "p", "Người lao động muốn nghỉ phải báo trước 45 ngày và bồi thường một tháng lương nếu không báo đủ thời hạn. Công ty được chấm dứt hợp đồng khi cần, báo trước 03 ngày."),
        ("h7", "h", "Điều 7. Bảo mật"),
        ("p", "p", "Người lao động giữ bí mật thông tin kinh doanh của công ty và không làm việc cho đối thủ trong 12 tháng sau khi nghỉ."),
        ("ky", "k", "NGƯỜI SỬ DỤNG LAO ĐỘNG|NGƯỜI LAO ĐỘNG"),
    ]


def hd_dai_ly():
    return [
        ("tieude", "t", "HỢP ĐỒNG ĐẠI LÝ PHÂN PHỐI"),
        ("so", "c", "Số: 08/2026/HĐĐL"),
        ("p", "p", "Ngày 04 tháng 11 năm 2026. Bên cung cấp (Bên A): CÔNG TY TNHH ĐỒ GIA DỤNG AN KHANG (mã số thuế 0000000007). Đại lý (Bên B): CÔNG TY TNHH THƯƠNG MẠI PHÚC LỘC (mã số thuế 0000000008). Hai bên có người đại diện ký là Giám đốc mỗi bên."),
        ("h1", "h", "Điều 1. Khu vực"),
        ("p", "p", "Bên B là đại lý bán sản phẩm của Bên A tại khu vực ba tỉnh phía Bắc. Bên B được độc quyền trong khu vực, và không được bán hàng cạnh tranh của hãng khác."),
        ("h2", "h", "Điều 2. Chỉ tiêu"),
        ("p", "p", "Bên B đạt doanh số tối thiểu 500.000.000 đồng mỗi quý. Quý nào không đạt thì Bên A có quyền chấm dứt hợp đồng và thu hồi độc quyền."),
        ("h3", "h", "Điều 3. Chiết khấu"),
        ("p", "p", "Bên B được hưởng chiết khấu 25% trên giá niêm yết. Bên A có quyền điều chỉnh chiết khấu đơn phương khi thông báo trước 07 ngày."),
        ("h4", "h", "Điều 4. Ký quỹ và công nợ"),
        ("p", "p", "Bên B nộp ký quỹ 200.000.000 đồng; Bên A giữ trong suốt thời hạn hợp đồng. Hạn mức công nợ 300.000.000 đồng."),
        ("h5", "h", "Điều 5. Nhãn hiệu"),
        ("p", "p", "Bên B được dùng nhãn hiệu của Bên A trong biển hiệu và quảng cáo, chi phí quảng cáo do Bên B chịu."),
        ("h6", "h", "Điều 6. Chấm dứt"),
        ("p", "p", "Khi chấm dứt hợp đồng, Bên B tự xử lý hàng còn lại và Bên A không phải bồi thường hay mua lại."),
        ("ky", "k", "ĐẠI DIỆN BÊN A|ĐẠI DIỆN BÊN B"),
    ]


def hd_thi_cong():
    return [
        ("tieude", "t", "HỢP ĐỒNG THI CÔNG CẢI TẠO NỘI THẤT"),
        ("so", "c", "Số: 17/2026/HĐTC"),
        ("p", "p", "Ngày 06 tháng 11 năm 2026. Chủ nhà (Bên A): Ông Hoàng Văn Mẫu. Nhà thầu (Bên B): CÔNG TY TNHH XÂY DỰNG VÀ NỘI THẤT KIM NGÂN (mã số thuế 0000000009), do Bà Ngô Thị Thử, chức vụ Giám đốc, đại diện."),
        ("h1", "h", "Điều 1. Phạm vi và giá"),
        ("p", "p", "Bên B cải tạo căn hộ của Bên A tại địa chỉ ghi trong phụ lục, giá trọn gói 450.000.000 đồng, theo bản vẽ và bảng khối lượng đính kèm."),
        ("h2", "h", "Điều 2. Tiến độ"),
        ("p", "p", "Bên B bắt đầu thi công sau khi nhận tạm ứng và hoàn thành trong 90 ngày. Mỗi ngày chậm, Bên B bị phạt 0,5% giá trị hợp đồng."),
        ("h3", "h", "Điều 3. Thanh toán"),
        ("p", "p", "Tạm ứng 30%. Hai đợt tiếp theo mỗi đợt 30% theo tiến độ. Bên A giữ lại 10% giá trị hợp đồng làm tiền bảo hành trong 24 tháng."),
        ("h4", "h", "Điều 4. Phát sinh"),
        ("p", "p", "Mọi việc phát sinh do Bên A yêu cầu miệng đều do Bên B tự chịu chi phí."),
        ("h5", "h", "Điều 5. Nghiệm thu"),
        ("p", "p", "Bên A kiểm tra khi Bên B báo hoàn thành. Sau 03 ngày Bên A không phản hồi thì công trình được coi như đã nghiệm thu."),
        ("h6", "h", "Điều 6. Vật tư"),
        ("p", "p", "Vật tư do Bên B cấp theo danh mục đính kèm; Bên B được thay thế bằng vật tư tương đương khi cần."),
        ("ky", "k", "ĐẠI DIỆN BÊN A|ĐẠI DIỆN BÊN B"),
    ]


# ---------------------------------------------------------------- ghi Word
def _font(r, size=12, bold=None):
    r.font.name = "Times New Roman"
    rpr = r._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), "Times New Roman")
    r.font.size = Pt(size)
    if bold is not None:
        r.font.bold = bold


def ghi_docx(duong, khoi):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(12)
    for _k, kind, nd in khoi:
        if kind in ("t", "c"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(8)
            _font(p.add_run(nd), 14 if kind == "t" else 12, kind == "t")
        elif kind == "h":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            _font(p.add_run(nd), 12, True)
        elif kind == "p":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(6)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _font(p.add_run(nd), 12)
        elif kind == "k":
            a, b = nd.split("|")
            tb = doc.add_table(rows=2, cols=2)
            tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            for j, t in enumerate((a, b)):
                c = tb.rows[0].cells[j]
                c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                _font(c.paragraphs[0].add_run(t), 12, True)
                c2 = tb.rows[1].cells[j]
                c2.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                _font(c2.paragraphs[0].add_run("(ký, ghi rõ họ tên)"), 11)
        elif kind == "b":
            tb = doc.add_table(rows=len(nd), cols=len(nd[0]))
            tb.style = "Table Grid"
            for i, r in enumerate(nd):
                for j, t in enumerate(r):
                    c = tb.rows[i].cells[j]
                    _font(c.paragraphs[0].add_run(t), 11, i == 0)
            doc.add_paragraph()
    # số trang ở chân trang
    f = sec.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for typ, txt in (("begin", None), ("instr", " PAGE "), ("end", None)):
        r = f.add_run()
        if typ == "instr":
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = txt
            r._r.append(it)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), typ)
            r._r.append(fc)
    cp = doc.core_properties
    cp.author = ""
    cp.last_modified_by = ""
    cp.title = ""
    cp.created = datetime.datetime(2026, 11, 1, 9, 0, 0)
    cp.modified = datetime.datetime(2026, 11, 1, 9, 0, 0)
    doc.save(str(duong))


def tao_docx():
    ghi_docx(RA / "dich-vu-ban-goc.docx", V0)
    ghi_docx(RA / "dich-vu-khach-sua-1.docx", tinh_v1())
    ghi_docx(RA / "dich-vu-khach-sua-2.docx", tinh_v2())
    ghi_docx(RA / "mua-ban-mau.docx", hd_mua_ban())
    ghi_docx(RA / "thue-nha-mau.docx", hd_thue_nha())
    ghi_docx(RA / "lao-dong-mau.docx", hd_lao_dong())
    ghi_docx(RA / "dai-ly-mau.docx", hd_dai_ly())
    ghi_docx(RA / "thi-cong-mau.docx", hd_thi_cong())
    print("Đã tạo các tệp .docx trong", RA)


# ---------------------------------------------------------------- PDF
def tim_soffice():
    ro = os.environ.get("SOFFICE")
    cho = [ro] if ro else []
    cho += [shutil.which("soffice") or "", "/Applications/LibreOffice.app/Contents/MacOS/soffice",
            r"C:\Program Files\LibreOffice\program\soffice.exe"]
    for c in cho:
        if c and Path(c).is_file():
            return c
    return None


def docx_sang_pdf(docx, ra_pdf):
    so = tim_soffice()
    if not so:
        print("Không có LibreOffice nên không tạo được PDF có lớp chữ.")
        sys.exit(3)
    tam = Path(tempfile.mkdtemp(prefix="hd_lo_"))
    try:
        r = subprocess.run([so, "--headless", "--norestore", f"-env:UserInstallation={(tam / 'hs').as_uri()}",
                            "--convert-to", "pdf", "--outdir", str(tam), str(docx)],
                           capture_output=True, text=True, timeout=180)
        pdf = tam / (Path(docx).stem + ".pdf")
        if not pdf.exists():
            print("LibreOffice không tạo được PDF:", (r.stdout + r.stderr)[-300:])
            sys.exit(1)
        shutil.copyfile(pdf, ra_pdf)
    finally:
        shutil.rmtree(tam, ignore_errors=True)


def lam_hu_trang(img, seed):
    """Giả ảnh quét xấu vừa phải: hơi nghiêng, hơi mờ, nền xám nhạt, có nhiễu."""
    from PIL import Image, ImageFilter, ImageOps
    rng = random.Random(seed)
    g = img.convert("L")
    g = ImageOps.autocontrast(g)
    g = g.point(lambda v: int(30 + v * 0.80))  # chữ không còn đen tuyền, nền xám nhạt
    g = g.rotate(1.2 + 0.3 * rng.random(), resample=Image.BICUBIC, fillcolor=235)
    g = g.filter(ImageFilter.GaussianBlur(0.8))
    px = g.load()
    w, h = g.size
    for _ in range(w * h // 40):
        x, y = rng.randrange(w), rng.randrange(h)
        px[x, y] = max(0, min(255, px[x, y] + rng.randint(-26, 26)))
    return g


def tao_pdf():
    import pypdfium2 as pdfium
    from PIL import Image
    docx_sang_pdf(RA / "dich-vu-khach-sua-1.docx", RA / "dich-vu-khach-sua-1.pdf")
    pdf = pdfium.PdfDocument(str(RA / "dich-vu-khach-sua-1.pdf"))
    trang = []
    for i in range(len(pdf)):
        img = pdf[i].render(scale=150 / 72).to_pil()
        trang.append(lam_hu_trang(img, 100 + i).convert("RGB"))
    trang[0].save(RA / "dich-vu-khach-sua-1-quet.pdf", "PDF", resolution=150.0, save_all=True, append_images=trang[1:], quality=55)
    # ảnh chụp từng trang (một tệp mỗi trang), giả ảnh điện thoại, từ bản khách sửa lần 2
    docx_sang_pdf(RA / "dich-vu-khach-sua-2.docx", RA / "_tam.pdf")
    pdf2 = pdfium.PdfDocument(str(RA / "_tam.pdf"))
    d = RA / "anh-chup-lan-2"
    d.mkdir(exist_ok=True)
    for i in range(len(pdf2)):
        img = lam_hu_trang(pdf2[i].render(scale=130 / 72).to_pil(), 200 + i)
        img.save(d / f"trang-{i + 1}.jpg", "JPEG", quality=60)
    pdf2.close()
    (RA / "_tam.pdf").unlink()
    print("Đã tạo PDF có lớp chữ, PDF ảnh quét và ảnh chụp trong", RA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    tao_docx()
    if a.pdf:
        tao_pdf()


if __name__ == "__main__":
    main()
