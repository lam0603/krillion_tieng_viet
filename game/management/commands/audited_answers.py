"""Tên thường dùng bổ sung sau rà soát. Nguồn đối chiếu:

https://science.nasa.gov/solar-system/planets/
https://asean.org/wp-content/uploads/2025/11/Updated_SG-Dr-Kao-Remarks-for-the-Ceremony-for-the-Deposity-of-Instruments-of-Accession-by-Ti.pdf
https://vietnam.travel/things-to-do/guide-vietnamese-street-food
https://oceanservice.noaa.gov/facts/coral.html
"""

ADDITIONS = {
    'Kể tên một con vật thường gặp': ['Kiến ba khoang', 'Bọ ngựa', 'Bọ cánh cứng'],
    'Kể tên một con vật sống dưới nước': ['Cá sấu', 'Rùa nước', 'Ốc biển'],
    'Kể tên một loại rau hoặc củ': ['Khoai mì|Củ khoai mì|Củ sắn mì'],
    'Kể tên một loại thời tiết hoặc hiện tượng thời tiết': ['Mưa lớn', 'Mưa nhỏ', 'Mưa dông', 'Mưa axit', 'Sương muối', 'Mưa băng', 'Mưa nắng'],
    'Kể tên một tỉnh hoặc thành phố của Việt Nam': ['Hạ Long|Thành phố Hạ Long|TP Hạ Long', 'Việt Trì|Thành phố Việt Trì|TP Việt Trì'],
}

ALIASES = {
    'Kể tên một hành tinh trong Hệ Mặt Trời': {
        'Sao Thủy': ['Hành tinh Thủy'], 'Sao Kim': ['Hành tinh Kim'],
        'Sao Hỏa': ['Hành tinh Hỏa'], 'Sao Mộc': ['Hành tinh Mộc'],
        'Sao Thổ': ['Hành tinh Thổ'], 'Sao Thiên Vương': ['Thiên Vương'],
        'Sao Hải Vương': ['Hải Vương'], 'Trái Đất': ['Hành tinh Trái Đất'],
    },
    'Kể tên một quốc gia ở Đông Nam Á': {'Myanmar': ['Burma'], 'Timor-Leste': ['Timor'], 'Brunei': ['Brunei Darussalam']},
    'Kể tên một môn học ở trường': {'Lịch sử': ['Sử'], 'Giáo dục công dân': ['GDCD'], 'Giáo dục thể chất': ['Thể chất'], 'Công nghệ': ['Kỹ thuật công nghệ']},
    'Kể tên một loài chim': {'Vẹt': ['Chim vẹt'], 'Quạ': ['Chim quạ'], 'Thiên nga': ['Chim thiên nga'], 'Hải âu': ['Chim hải âu'], 'Đại bàng': ['Chim đại bàng'], 'Đà điểu': ['Chim đà điểu']},
    'Kể tên một loại rau hoặc củ': {'Bí đỏ': ['Bí ngô'], 'Rau mùi': ['Rau ngò', 'Ngò'], 'Rau ngót': ['Bồ ngót'], 'Hành lá': ['Hành hoa'], 'Cải bó xôi': ['Rau bina', 'Bina']},
    'Kể tên một loại trái cây': {'Chuối': ['Quả chuối', 'Trái chuối'], 'Cam': ['Quả cam', 'Trái cam'], 'Táo': ['Quả táo', 'Trái táo'], 'Xoài': ['Quả xoài', 'Trái xoài'], 'Ổi': ['Quả ổi', 'Trái ổi'], 'Dưa hấu': ['Quả dưa hấu', 'Trái dưa hấu'], 'Thanh long': ['Quả thanh long', 'Trái thanh long'], 'Mít': ['Quả mít', 'Trái mít'], 'Dừa': ['Quả dừa', 'Trái dừa'], 'Đu đủ': ['Quả đu đủ', 'Trái đu đủ']},
    'Kể tên một dụng cụ nhà bếp': {'Bếp ga': ['Bếp gas'], 'Nồi cơm điện': ['Nồi cơm'], 'Lò vi sóng': ['Lò vi ba'], 'Dụng cụ mở hộp': ['Khui hộp'], 'Xẻng lật': ['Sạn']},
    'Kể tên một phương tiện giao thông': {'Trực thăng': ['Máy bay trực thăng'], 'Tàu thủy': ['Tàu thuỷ'], 'Xe cứu hỏa': ['Xe chữa cháy'], 'Xe máy': ['Xe gắn máy'], 'Xe khách': ['Ô tô khách']},
    'Kể tên một nghề nghiệp': {'Lính cứu hỏa': ['Lính chữa cháy', 'Cảnh sát cứu hỏa'], 'Thợ cắt tóc': ['Thợ hớt tóc'], 'Họa sĩ': ['Hoạ sĩ'], 'Nông dân': ['Nhà nông']},
    'Kể tên một món ăn Việt Nam': {'Phở': ['Phở Việt Nam'], 'Mì Quảng': ['Mỳ Quảng'], 'Bánh mì': ['Bánh mỳ']},
    'Kể tên một loại bánh': {'Bánh mì': ['Bánh mỳ'], 'Bánh flan': ['Flan'], 'Bánh bông lan': ['Bông lan']},
    'Kể tên một loại đồ uống': {'Nước lọc': ['Nước uống'], 'Nước chanh': ['Nước chanh ép'], 'Nước ngọt': ['Nước giải khát'], 'Cà phê': ['Cafe', 'Coffee']},
    'Kể tên một đồ vật trong lớp học': {'Thước kẻ': ['Cây thước'], 'Tẩy': ['Cục gôm'], 'Cục gọt bút chì': ['Gọt bút chì', 'Chuốt bút chì']},
    'Kể tên một thứ thường mang khi đi du lịch': {'Căn cước công dân': ['CCCD'], 'Hộ chiếu': ['Passport'], 'Vali': ['Va li'], 'Kem chống nắng': ['KCN']},
    'Kể tên một thiết bị điện tử': {'Điện thoại': ['Điện thoại di động'], 'Máy tính bảng': ['Ipad'], 'Máy photocopy': ['Máy photo']},
    'Kể tên một vật dụng trong phòng ngủ': {'Gương': ['Kiếng'], 'Rèm cửa': ['Màn cửa']},
    'Kể tên một loại thời tiết hoặc hiện tượng thời tiết': {'Nắng': ['Trời nắng'], 'Mưa': ['Trời mưa'], 'Gió': ['Trời gió'], 'Rét': ['Trời rét'], 'Tuyết': ['Tuyết rơi']},
}

# Danh từ chỉ con vật thường được người chơi nhập với từ "con".
ANIMAL_TOPICS = {
    'Kể tên một con vật thường gặp', 'Kể tên một con vật sống dưới nước',
    'Kể tên một loài động vật có vú', 'Kể tên một loài chim', 'Kể tên một loài côn trùng',
}
