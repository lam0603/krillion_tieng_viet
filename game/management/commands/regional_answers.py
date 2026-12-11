"""Bổ sung có đối chiếu nguồn; xem ANSWER_QA.md để biết phạm vi và giới hạn."""

BIRDS = 'Kể tên một loài chim'
ADDITIONS = {
    BIRDS: [
        'Gà', 'Vịt', 'Ngan|Vịt xiêm', 'Ngỗng', 'Gà tây', 'Gà rừng',
        'Chim cu ngói', 'Chim cu sen', 'Chim cu luồng', 'Chim cu xanh',
        'Chim cổ rắn|Điêng điểng', 'Chim cà kheo', 'Chim choi choi',
        'Chim choi choi vàng', 'Chim choi choi nhỏ', 'Chim te vàng|Te te hoạch',
        'Chim gà lôi nước', 'Chim mòng bể', 'Chim nhàn', 'Chim nuốc bụng đỏ',
        'Chim bồng chanh rừng', 'Chim niệc nâu', 'Chim choắt bụng trắng',
        'Chim rẽ giun',
    ],
    'Kể tên một con vật thường gặp': ['Sên', 'Con vắt|Vắt'],
    'Kể tên một loại rau hoặc củ': ['Ngô|Bắp|Trái bắp|Quả ngô', 'Sả|Củ sả'],
    'Kể tên một loại trái cây': ['Quả roi|Roi|Trái roi|Mận miền Nam|Mận Nam Bộ'],
    'Kể tên một phương tiện giao thông': ['Ghe|Chiếc ghe'],
    'Kể tên một loại thời tiết hoặc hiện tượng thời tiết': ['Mưa ngâu', 'Gió mùa', 'Nồm ẩm', 'Gió Lào', 'Hạn hán'],
    'Kể tên một loài động vật có vú': ['Sao la', 'Chuột lang', 'Cầy vòi hương'],
    'Kể tên một loài côn trùng': ['Bọ nước'],
    'Kể tên một quốc gia ở châu Âu': ['Nga'],
}

ALIASES = {
    'Kể tên một tỉnh hoặc thành phố của Việt Nam': {'Hà Nội': ['Thành phố Hà Nội', 'TP Hà Nội'], 'Hải Phòng': ['TP Hải Phòng'], 'Đà Nẵng': ['TP Đà Nẵng'], 'Cần Thơ': ['TP Cần Thơ'], 'Phan Rang': ['Phan Rang Tháp Chàm', 'Phan Rang - Tháp Chàm']},
    'Kể tên một quốc gia ở Đông Nam Á': {'Philippines': ['Phi Luật Tân'], 'Indonesia': ['Inđônêxia'], 'Singapore': ['Tân Gia Ba'], 'Malaysia': ['Mã Lai']},
    'Kể tên một quốc gia ở châu Âu': {'Nga': ['Liên bang Nga'], 'Đức': ['Cộng hòa Liên bang Đức'], 'Pháp': ['Cộng hòa Pháp'], 'Hà Lan': ['Vương quốc Hà Lan'], 'Ý': ['Italy'], 'Séc': ['Czech', 'Czechia']},
    'Kể tên một loại trái cây': {'Mận': ['Mận Bắc', 'Mận Hà Nội'], 'Dứa': ['Trái khóm', 'Trái dứa', 'Quả thơm', 'Quả khóm'], 'Quả tắc': ['Tắc', 'Quất', 'Trái tắc'], 'Quả trứng gà': ['Trái trứng gà', 'Lêkima']},
    'Kể tên một con vật thường gặp': {'Ngan': ['Vịt xiêm'], 'Cá lóc': ['Cá quả', 'Cá chuối', 'Cá tràu'], 'Giun đất': ['Giun', 'Trùn', 'Trùn đất'], 'Lợn': ['Heo'], 'Hổ': ['Cọp']},
    'Kể tên một con vật sống dưới nước': {'Cá lóc': ['Cá chuối', 'Cá tràu'], 'Nghêu': ['Ngao'], 'Cá chẽm': ['Cá vược']},
    'Kể tên một loài động vật có vú': {'Lợn': ['Heo'], 'Hổ': ['Cọp'], 'Gorilla': ['Gô ri la'], 'Kangaroo': ['Kăng gu ru']},
    'Kể tên một môn thể thao': {'Bóng đá': ['Đá banh', 'Đá bóng'], 'Bơi lội': ['Bơi lội thể thao'], 'Billiards': ['Bi da'], 'Bóng chuyền': ['Đánh bóng chuyền']},
    'Kể tên một màu sắc': {'Xanh lá': ['Xanh lá cây'], 'Xanh dương': ['Màu xanh dương', 'Màu xanh lam'], 'Đỏ': ['Màu đỏ'], 'Vàng': ['Màu vàng'], 'Đen': ['Màu đen'], 'Trắng': ['Màu trắng']},
    'Kể tên một nhạc cụ': {'Guitar': ['Đàn ghi-ta', 'Đàn ghi ta'], 'Violin': ['Đàn violin', 'Đàn vi ô lông'], 'Đàn kèn melodica': ['Kèn phím', 'Pianica'], 'Đàn bầu': ['Độc huyền cầm']},
    'Kể tên một dụng cụ nhà bếp': {'Tô': ['Chén', 'Cái bát', 'Cái tô', 'Cái chén'], 'Muỗng': ['Cái thìa', 'Cái muỗng'], 'Vá': ['Cái vá', 'Cái muôi'], 'Đũa': ['Đôi đũa'], 'Cốc': ['Cái ly', 'Cái cốc'], 'Phin cà phê': ['Phin cafe']},
    'Kể tên một loại rau hoặc củ': {'Củ năng': ['Củ mã thầy', 'Mã thầy'], 'Rau diếp cá': ['Rau giấp cá', 'Giấp cá'], 'Củ đậu': ['Củ sắn'], 'Khoai mì': ['Củ mì', 'Củ mỳ'], 'Rau tần ô': ['Tần ô', 'Rau cải cúc'], 'Rau om': ['Rau ngổ'], 'Bạc hà nấu canh': ['Dọc mùng'], 'Củ hành tăm': ['Củ nén', 'Hành nén']},
    'Kể tên một nghề nghiệp': {'Tài xế': ['Bác tài'], 'Nhân viên giao hàng': ['Shipper'], 'Thợ xây': ['Thợ hồ'], 'Nhà văn': ['Tác giả văn học']},
    'Kể tên một môn học ở trường': {'Ngữ văn': ['Môn văn'], 'Toán': ['Môn toán'], 'Tiếng Anh': ['Môn tiếng Anh'], 'Giáo dục quốc phòng và an ninh': ['Quốc phòng an ninh', 'GDQPAN']},
    'Kể tên một món ăn Việt Nam': {'Đậu phụ rán': ['Đậu hũ chiên', 'Đậu hũ rán'], 'Cơm chiên': ['Cơm rang'], 'Chả giò': ['Nem rán'], 'Canh khổ qua': ['Canh mướp đắng'], 'Thịt kho trứng': ['Thịt kho tàu']},
    'Kể tên một loại đồ uống': {'Sữa ngô': ['Sữa bắp'], 'Nước ép dứa': ['Nước ép thơm', 'Nước ép khóm'], 'Nước chanh dây': ['Nước chanh leo'], 'Trà nhài': ['Trà lài']},
    'Kể tên một loài hoa': {'Hoa nhài': ['Hoa lài'], 'Hoa dâm bụt': ['Hoa bụp'], 'Hoa phượng': ['Hoa phượng vĩ'], 'Hoa sen': ['Bông sen'], 'Hoa hồng': ['Bông hồng'], 'Hoa cúc': ['Bông cúc']},
    'Kể tên một bộ phận trên cơ thể người': {'Đầu gối': ['Đầu gối chân'], 'Lông mày': ['Chân mày'], 'Lông mi': ['Lông nheo'], 'Dạ dày': ['Bao tử'], 'Nướu': ['Lợi'], 'Khuỷu tay': ['Cùi chỏ'], 'Bụng': ['Cái bụng']},
    'Kể tên một đồ vật trong lớp học': {'Bút bi': ['Viết bi', 'Cây viết bi'], 'Bút chì': ['Viết chì', 'Cây viết chì'], 'Vở': ['Quyển vở', 'Quyển tập'], 'Tẩy': ['Gôm', 'Cục gôm'], 'Ba lô': ['Balo']},
    'Kể tên một thứ thường mang khi đi du lịch': {'Mũ': ['Nón'], 'Ô': ['Dù'], 'Tất': ['Vớ'], 'Bàn chải đánh răng': ['Bàn chải răng'], 'Áo phông': ['Áo thun'], 'Khăn quàng': ['Khăn choàng']},
    'Kể tên một loại bánh': {'Bánh da lợn': ['Bánh da heo'], 'Bánh phu thê': ['Bánh xu xê'], 'Bánh khoai mì': ['Bánh sắn', 'Bánh củ mì'], 'Bánh đậu phộng': ['Bánh lạc'], 'Bánh giầy': ['Bánh dày']},
    'Kể tên một loài côn trùng': {'Chấy': ['Chí'], 'Bọ ngựa': ['Bọ ngựa cầu nguyện'], 'Bướm đêm': ['Ngài'], 'Gián': ['Con gián nhà']},
    'Kể tên một loại thời tiết hoặc hiện tượng thời tiết': {'Dông': ['Giông'], 'Sương mù': ['Trời sương mù'], 'Mưa phùn': ['Mưa bụi']},
    'Kể tên một thiết bị điện tử': {'Tivi': ['Máy truyền hình'], 'Điện thoại': ['Điện thoại cầm tay'], 'Máy tính xách tay': ['Máy laptop', 'Máy vi tính xách tay'], 'Tai nghe': ['Ống nghe tai'], 'Máy nghe radio': ['Máy ra đi ô']},
    'Kể tên một vật dụng trong phòng ngủ': {'Chăn': ['Cái mền', 'Cái chăn'], 'Màn': ['Cái mùng', 'Mùng ngủ'], 'Đệm': ['Tấm nệm'], 'Gương': ['Cái kiếng', 'Tấm gương'], 'Bàn ủi': ['Bàn là']},
}

for number, name in enumerate(('Tháng một', 'Tháng hai', 'Tháng ba', 'Tháng tư', 'Tháng năm', 'Tháng sáu', 'Tháng bảy', 'Tháng tám', 'Tháng chín', 'Tháng mười', 'Tháng mười một', 'Tháng mười hai'), 1):
    ALIASES.setdefault('Kể tên một tháng trong năm', {})[name] = [str(number)]
ALIASES['Kể tên một tháng trong năm']['Tháng mười hai'].append('Tháng chạp')
