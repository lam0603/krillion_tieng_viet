from django.core.management.base import BaseCommand
from game.models import Topic
from .answer_expansions import ADDITIONS, ALIASES
from .more_answers import MORE_ANSWERS
from .extra_answers import EXTRA_ANSWERS
from .more_common_answers import MORE_COMMON_ANSWERS
from .verified_answers import VERIFIED_ADDITIONS, VERIFIED_ALIASES
from .audited_answers import ADDITIONS as AUDITED_ADDITIONS, ALIASES as AUDITED_ALIASES, ANIMAL_TOPICS
from .regional_answers import ADDITIONS as REGIONAL_ADDITIONS, ALIASES as REGIONAL_ALIASES, BIRDS
from .local_answers import ADDITIONS as LOCAL_ADDITIONS, ALIASES as LOCAL_ALIASES
from .new_topics import NEW_TOPICS

TOPICS = {
    'Kể tên một tỉnh hoặc thành phố của Việt Nam': ['Hà Nội', 'Hồ Chí Minh|Thành phố Hồ Chí Minh|Sài Gòn|TPHCM', 'Hải Phòng', 'Đà Nẵng', 'Cần Thơ', 'Huế', 'Cao Bằng', 'Lạng Sơn', 'Quảng Ninh', 'Bắc Ninh', 'Hưng Yên', 'Ninh Bình', 'Quảng Trị', 'Quảng Ngãi', 'Gia Lai', 'Khánh Hòa', 'Lâm Đồng', 'Đắk Lắk|Đắc Lắc', 'Đồng Nai', 'Tây Ninh', 'Đồng Tháp', 'Vĩnh Long', 'Cà Mau', 'An Giang', 'Lào Cai', 'Tuyên Quang', 'Điện Biên', 'Lai Châu', 'Sơn La', 'Phú Thọ', 'Thái Nguyên', 'Thanh Hóa', 'Nghệ An', 'Hà Tĩnh'],
    'Kể tên một quốc gia ở Đông Nam Á': ['Việt Nam', 'Lào', 'Campuchia|Cam-pu-chia', 'Thái Lan', 'Myanmar|Miến Điện', 'Malaysia|Ma-lai-xi-a', 'Singapore|Xin-ga-po', 'Indonesia|In-đô-nê-xi-a', 'Philippines|Phi-líp-pin', 'Brunei|Bru-nây', 'Timor-Leste|Đông Timor'],
    'Kể tên một loại trái cây': ['Táo', 'Cam', 'Quýt', 'Bưởi', 'Chuối', 'Xoài', 'Mít', 'Sầu riêng', 'Chôm chôm', 'Măng cụt', 'Thanh long', 'Dưa hấu', 'Dưa lưới', 'Nho', 'Dâu tây', 'Nhãn', 'Vải', 'Ổi', 'Lê', 'Đu đủ', 'Dứa|Thơm|Khóm', 'Bơ', 'Mãng cầu', 'Kiwi', 'Hồng xiêm|Sa pô chê', 'Mận', 'Đào', 'Lựu', 'Chanh', 'Dừa'],
    'Kể tên một con vật thường gặp': ['Chó', 'Mèo', 'Gà', 'Vịt', 'Ngan', 'Ngỗng', 'Lợn|Heo', 'Bò', 'Trâu', 'Ngựa', 'Dê', 'Cừu', 'Thỏ', 'Chuột', 'Voi', 'Hổ|Cọp', 'Sư tử', 'Khỉ', 'Cá', 'Ếch', 'Rắn', 'Rùa', 'Cua', 'Tôm', 'Chim', 'Ong', 'Bướm', 'Kiến', 'Cá sấu', 'Hươu'],
    'Kể tên một môn thể thao': ['Bóng đá', 'Bóng chuyền', 'Bóng rổ', 'Bóng bàn', 'Cầu lông', 'Quần vợt|Tennis', 'Bơi lội|Bơi', 'Điền kinh', 'Cầu mây', 'Đá cầu', 'Bóng chày', 'Bóng bầu dục', 'Golf', 'Cờ vua', 'Cờ tướng', 'Boxing|Quyền anh', 'Đấu kiếm', 'Đua xe', 'Đạp xe', 'Bắn cung', 'Cử tạ', 'Thể dục dụng cụ', 'Karate', 'Taekwondo', 'Judo'],
}
# Danh sách mở rộng được biên soạn theo các tập hợp quen thuộc, tĩnh.
TOPICS.update({
    'Kể tên một tháng trong năm': ['Tháng một|Tháng 1|Tháng giêng', 'Tháng hai|Tháng 2', 'Tháng ba|Tháng 3', 'Tháng tư|Tháng 4', 'Tháng năm|Tháng 5', 'Tháng sáu|Tháng 6', 'Tháng bảy|Tháng 7', 'Tháng tám|Tháng 8', 'Tháng chín|Tháng 9', 'Tháng mười|Tháng 10', 'Tháng mười một|Tháng 11', 'Tháng mười hai|Tháng 12'],
    'Kể tên một hành tinh trong Hệ Mặt Trời': ['Sao Thủy|Thủy tinh|Mercury', 'Sao Kim|Kim tinh|Venus', 'Trái Đất|Địa Cầu|Earth', 'Sao Hỏa|Hỏa tinh|Mars', 'Sao Mộc|Mộc tinh|Jupiter', 'Sao Thổ|Thổ tinh|Saturn', 'Sao Thiên Vương|Thiên Vương tinh|Uranus', 'Sao Hải Vương|Hải Vương tinh|Neptune'],
    'Kể tên một màu sắc': ['Đỏ', 'Cam', 'Vàng', 'Xanh lá|Xanh lục', 'Xanh dương|Xanh lam', 'Tím', 'Hồng', 'Nâu', 'Đen', 'Trắng', 'Xám|Ghi', 'Bạc', 'Be|Kem', 'Xanh ngọc', 'Đỏ tía'],
    'Kể tên một nhạc cụ': ['Đàn piano|Piano|Dương cầm', 'Guitar|Đàn ghi ta|Ghi ta', 'Violin|Vĩ cầm', 'Sáo', 'Trống', 'Đàn tranh', 'Đàn bầu', 'Đàn nguyệt', 'Đàn nhị', 'Kèn trumpet|Trumpet', 'Kèn saxophone|Saxophone', 'Kèn harmonica|Harmonica', 'Ukulele|Ukelele', 'Đàn organ|Organ', 'Cello|Đại hồ cầm', 'Kèn clarinet|Clarinet', 'Đàn harp|Hạc cầm', 'Đàn accordion|Accordion', 'Đàn tỳ bà', 'Đàn tam thập lục'],
    'Kể tên một dụng cụ nhà bếp': ['Nồi', 'Chảo', 'Dao', 'Thớt', 'Muỗng|Thìa', 'Đũa', 'Vá|Muôi', 'Rây|Rây lọc', 'Rổ', 'Tô|Bát', 'Đĩa', 'Nĩa|Dĩa', 'Kéo', 'Máy xay', 'Nồi cơm điện', 'Ấm đun nước|Ấm nước', 'Lò nướng', 'Lò vi sóng', 'Bếp ga', 'Bếp điện', 'Cốc|Ly', 'Dụng cụ bào', 'Cây cán bột', 'Cối', 'Chày'],
    'Kể tên một loại rau hoặc củ': ['Cà rốt', 'Khoai tây', 'Khoai lang', 'Cải bắp|Bắp cải', 'Cải thảo', 'Cải ngọt', 'Rau muống', 'Rau dền', 'Rau ngót', 'Rau mồng tơi|Mồng tơi', 'Cà chua', 'Dưa chuột|Dưa leo', 'Bí đỏ', 'Bí xanh|Bí đao', 'Mướp', 'Khổ qua|Mướp đắng', 'Củ cải trắng', 'Củ dền', 'Bông cải xanh|Súp lơ xanh', 'Súp lơ trắng|Bông cải trắng', 'Hành tây', 'Hành lá', 'Tỏi', 'Gừng', 'Ớt', 'Cà tím', 'Đậu bắp', 'Rau xà lách|Xà lách'],
    'Kể tên một con vật sống dưới nước': ['Cá heo', 'Cá voi', 'Cá mập', 'Cá ngừ', 'Cá hồi', 'Cá chép', 'Cá rô', 'Cá đuối', 'Cá ngựa', 'Bạch tuộc', 'Mực', 'Sứa', 'Tôm', 'Cua', 'Ghẹ', 'Ốc', 'Sò', 'Hến', 'Trai', 'Sao biển', 'Hải mã', 'Hải cẩu', 'Rùa biển', 'Cá hề', 'Cá nóc'],
    'Kể tên một phương tiện giao thông': ['Xe đạp', 'Xe máy', 'Ô tô|Xe hơi', 'Xe buýt|Xe bus', 'Xe tải', 'Xe cứu thương', 'Xe cứu hỏa', 'Xe taxi|Taxi', 'Xe điện', 'Tàu hỏa|Xe lửa', 'Tàu điện ngầm|Metro', 'Máy bay', 'Trực thăng', 'Tàu thủy', 'Thuyền', 'Ca nô|Cano', 'Phà', 'Xe xích lô|Xích lô', 'Xe ba gác', 'Xe trượt tuyết', 'Khinh khí cầu', 'Tàu ngầm'],
    'Kể tên một nghề nghiệp': ['Giáo viên|Thầy giáo|Cô giáo', 'Bác sĩ', 'Y tá|Điều dưỡng', 'Kỹ sư', 'Lập trình viên', 'Đầu bếp', 'Nông dân', 'Công an', 'Lính cứu hỏa', 'Phi công', 'Tài xế|Lái xe', 'Ca sĩ', 'Diễn viên', 'Họa sĩ', 'Nhạc sĩ', 'Nhà báo', 'Kiến trúc sư', 'Luật sư', 'Thợ mộc', 'Thợ may', 'Thợ điện', 'Dược sĩ', 'Nha sĩ', 'Thợ xây', 'Nhà khoa học'],
    'Kể tên một môn học ở trường': ['Toán|Toán học', 'Ngữ văn|Văn', 'Tiếng Việt', 'Tiếng Anh|Anh văn', 'Lịch sử', 'Địa lý|Địa lí', 'Vật lý|Vật lí', 'Hóa học|Hóa', 'Sinh học|Sinh', 'Tin học', 'Công nghệ', 'Âm nhạc|Nhạc', 'Mỹ thuật|Mĩ thuật', 'Giáo dục thể chất|Thể dục', 'Giáo dục công dân', 'Khoa học', 'Tự nhiên và xã hội', 'Tiếng Pháp', 'Tiếng Nhật', 'Tiếng Trung'],
    'Kể tên một quốc gia ở châu Âu': ['Pháp', 'Đức', 'Ý|Italia', 'Tây Ban Nha', 'Bồ Đào Nha', 'Anh|Vương quốc Anh', 'Ireland|Ai-len', 'Hà Lan', 'Bỉ', 'Thụy Sĩ', 'Áo', 'Ba Lan', 'Séc|Cộng hòa Séc', 'Slovakia', 'Hungary|Hung-ga-ri', 'Hy Lạp', 'Na Uy', 'Thụy Điển', 'Phần Lan', 'Đan Mạch', 'Iceland|Ai-xơ-len', 'Croatia', 'Romania|Ru-ma-ni', 'Bulgaria|Bun-ga-ri', 'Ukraine|Ukraina'],
    'Kể tên một loài chim': ['Chim sẻ|Sẻ', 'Chim bồ câu|Bồ câu', 'Đại bàng', 'Chim én|Én', 'Chim công|Công', 'Vẹt', 'Chim cánh cụt|Cánh cụt', 'Cú mèo|Cú', 'Chim ưng|Ưng', 'Chim hạc|Hạc', 'Đà điểu', 'Chim ruồi', 'Chim gõ kiến|Gõ kiến', 'Chim sáo|Sáo', 'Quạ', 'Thiên nga', 'Chim bói cá|Bói cá', 'Chim hồng hạc|Hồng hạc', 'Hải âu'],
})

TOPICS.update({
    'Kể tên một món ăn Việt Nam': ['Phở', 'Bún bò Huế|Bún bò', 'Bún chả', 'Bánh mì', 'Bánh cuốn', 'Bánh xèo', 'Bánh khọt', 'Bánh bèo', 'Bánh chưng', 'Bánh tét', 'Cơm tấm', 'Cơm gà', 'Cao lầu', 'Mì Quảng|Mỳ Quảng', 'Hủ tiếu', 'Bún riêu', 'Bún thang', 'Bún mắm', 'Bún đậu mắm tôm', 'Gỏi cuốn', 'Chả giò|Nem rán', 'Bò kho', 'Canh chua', 'Cá kho tộ', 'Cháo lòng', 'Xôi xéo', 'Bánh canh', 'Bánh giò', 'Bánh đúc', 'Nem nướng'],
    'Kể tên một loại đồ uống': ['Nước lọc', 'Trà|Chè', 'Cà phê', 'Sữa', 'Nước cam', 'Nước chanh', 'Nước dừa', 'Nước mía', 'Sinh tố', 'Trà sữa', 'Cacao|Ca cao', 'Sô cô la nóng', 'Nước ép táo', 'Nước ép dứa|Nước ép thơm', 'Nước ép cà rốt', 'Trà đào', 'Trà xanh', 'Trà đen', 'Sữa đậu nành|Sữa đậu tương', 'Sữa chua uống', 'Nước ngọt', 'Soda', 'Bia', 'Rượu vang', 'Nước tăng lực'],
    'Kể tên một loài hoa': ['Hoa hồng|Hồng', 'Hoa sen|Sen', 'Hoa cúc|Cúc', 'Hoa mai|Mai', 'Hoa đào|Đào', 'Hoa lan|Lan', 'Hoa hướng dương|Hướng dương', 'Hoa ly|Hoa ly ly|Ly', 'Hoa tulip|Tulip', 'Hoa cẩm chướng|Cẩm chướng', 'Hoa giấy', 'Hoa phượng|Phượng', 'Hoa bằng lăng|Bằng lăng', 'Hoa nhài|Hoa lài', 'Hoa sứ', 'Hoa súng|Súng', 'Hoa đồng tiền|Đồng tiền', 'Hoa thược dược|Thược dược', 'Hoa oải hương|Oải hương', 'Hoa mười giờ', 'Hoa dâm bụt|Dâm bụt', 'Hoa cẩm tú cầu|Cẩm tú cầu', 'Hoa mẫu đơn|Mẫu đơn', 'Hoa huệ|Huệ'],
    'Kể tên một bộ phận trên cơ thể người': ['Đầu', 'Tóc', 'Mắt', 'Tai', 'Mũi', 'Miệng', 'Răng', 'Lưỡi', 'Cổ', 'Vai', 'Cánh tay|Tay', 'Bàn tay', 'Ngón tay', 'Khuỷu tay', 'Ngực', 'Bụng', 'Lưng', 'Chân', 'Đùi', 'Đầu gối', 'Bàn chân', 'Ngón chân', 'Tim', 'Phổi', 'Gan', 'Não', 'Dạ dày', 'Thận', 'Da', 'Xương'],
    'Kể tên một đồ vật trong lớp học': ['Bàn', 'Ghế', 'Bảng', 'Phấn', 'Bút chì', 'Bút mực', 'Bút bi', 'Bút màu', 'Tẩy|Cục tẩy|Gôm', 'Thước kẻ|Thước', 'Compa|Com pa', 'Sách', 'Vở|Tập', 'Cặp sách|Cặp', 'Ba lô|Balo', 'Hộp bút', 'Máy chiếu', 'Máy tính', 'Kéo', 'Giấy', 'Bản đồ', 'Quả địa cầu', 'Bảng trắng', 'Bút lông', 'Hồ dán|Keo dán'],
    'Kể tên một thứ thường mang khi đi du lịch': ['Vali', 'Ba lô|Balo', 'Quần áo', 'Hộ chiếu', 'Vé máy bay', 'Tiền', 'Ví', 'Điện thoại', 'Bộ sạc|Sạc điện thoại', 'Máy ảnh', 'Bàn chải đánh răng', 'Kem đánh răng', 'Khăn tắm', 'Mũ|Nón', 'Kính râm', 'Kem chống nắng', 'Ô|Dù', 'Áo mưa', 'Giày', 'Dép', 'Bình nước', 'Thuốc', 'Bản đồ', 'Tai nghe', 'Sạc dự phòng'],
    'Kể tên một loại bánh': ['Bánh chưng', 'Bánh tét', 'Bánh mì', 'Bánh bao', 'Bánh cuốn', 'Bánh xèo', 'Bánh khọt', 'Bánh bèo', 'Bánh bột lọc', 'Bánh giò', 'Bánh đúc', 'Bánh gai', 'Bánh ít', 'Bánh da lợn', 'Bánh flan|Bánh caramel', 'Bánh bông lan|Bánh gato', 'Bánh quy', 'Bánh su kem', 'Bánh trung thu', 'Bánh pía', 'Bánh rán|Bánh cam', 'Bánh chuối', 'Bánh bò', 'Bánh cốm', 'Bánh phu thê|Bánh xu xê'],
    'Kể tên một loài côn trùng': ['Ong', 'Bướm', 'Kiến', 'Muỗi', 'Ruồi', 'Chuồn chuồn', 'Châu chấu', 'Cào cào', 'Dế', 'Bọ ngựa', 'Bọ rùa', 'Bọ cánh cứng', 'Ve sầu', 'Đom đóm', 'Gián', 'Mối', 'Bọ xít', 'Bọ chét', 'Chấy|Chí', 'Bướm đêm|Ngài', 'Kiến ba khoang', 'Bọ hung', 'Ong bắp cày', 'Ong mật', 'Bọ que'],
    'Kể tên một loại thời tiết hoặc hiện tượng thời tiết': ['Nắng', 'Mưa', 'Mưa phùn', 'Mưa đá', 'Tuyết', 'Sương mù', 'Gió', 'Bão', 'Dông|Giông', 'Sấm', 'Sét', 'Cầu vồng', 'Mây', 'Mưa rào', 'Lốc xoáy', 'Mưa bão', 'Sương giá', 'Mưa tuyết', 'Nắng nóng', 'Rét'],
    'Kể tên một thiết bị điện tử': ['Điện thoại', 'Máy tính|Máy vi tính', 'Máy tính xách tay|Laptop', 'Máy tính bảng|Tablet', 'Tivi|TV|Ti vi', 'Máy ảnh', 'Máy quay phim', 'Loa', 'Tai nghe', 'Đồng hồ thông minh', 'Máy in', 'Máy quét|Scanner', 'Máy chiếu', 'Bàn phím', 'Chuột máy tính', 'Màn hình', 'Router|Bộ định tuyến', 'Máy chơi game', 'Máy đọc sách', 'Máy ghi âm', 'Ổ cứng', 'USB|Ổ USB', 'Máy tính bỏ túi'],
    'Kể tên một loài động vật có vú': ['Con người|Người', 'Chó', 'Mèo', 'Voi', 'Hổ|Cọp', 'Sư tử', 'Bò', 'Trâu', 'Lợn|Heo', 'Dê', 'Cừu', 'Ngựa', 'Thỏ', 'Chuột', 'Khỉ', 'Vượn', 'Tinh tinh', 'Gorilla|Khỉ đột', 'Cá heo', 'Cá voi', 'Dơi', 'Gấu', 'Gấu trúc|Gấu mèo lớn', 'Hươu', 'Hươu cao cổ', 'Tê giác', 'Hà mã', 'Hải cẩu', 'Sóc', 'Kangaroo|Chuột túi'],
    'Kể tên một vật dụng trong phòng ngủ': ['Giường', 'Gối', 'Chăn|Mền', 'Đệm|Nệm', 'Ga giường|Drap giường', 'Tủ quần áo', 'Móc áo', 'Bàn', 'Ghế', 'Đèn ngủ', 'Quạt', 'Điều hòa|Máy lạnh', 'Rèm cửa', 'Gương', 'Đồng hồ báo thức', 'Tủ đầu giường', 'Thảm', 'Chăn điện', 'Màn|Mùng', 'Chăn ga gối', 'Giá sách'],
})

TOPICS.update(NEW_TOPICS)

class Command(BaseCommand):
    help = 'Tạo các chủ đề mẫu (cập nhật theo tên chủ đề).'
    def handle(self, *args, **options):
        for title, answers in TOPICS.items():
            expanded = [x.split('|') for x in answers]
            expanded.extend(x.split('|') for x in ADDITIONS.get(title, []))
            expanded.extend(x.split('|') for x in MORE_ANSWERS.get(title, []))
            expanded.extend(x.split('|') for x in EXTRA_ANSWERS.get(title, []))
            expanded.extend(x.split('|') for x in MORE_COMMON_ANSWERS.get(title, []))
            expanded.extend(x.split('|') for x in VERIFIED_ADDITIONS.get(title, []))
            expanded.extend(x.split('|') for x in AUDITED_ADDITIONS.get(title, []))
            # "Roi" là tên chung, không chỉ riêng giống mận An Phước.
            if title == 'Kể tên một loại trái cây':
                for item in expanded:
                    if item[0] == 'Mận An Phước' and 'Roi' in item:
                        item.remove('Roi')
            expanded.extend(x.split('|') for x in REGIONAL_ADDITIONS.get(title, []))
            expanded.extend(x.split('|') for x in LOCAL_ADDITIONS.get(title, []))
            for item in expanded:
                item.extend(alias for alias in ALIASES.get(title, {}).get(item[0], []) if alias not in item)
                item.extend(alias for alias in VERIFIED_ALIASES.get(title, {}).get(item[0], []) if alias not in item)
                item.extend(alias for alias in AUDITED_ALIASES.get(title, {}).get(item[0], []) if alias not in item)
                item.extend(alias for alias in REGIONAL_ALIASES.get(title, {}).get(item[0], []) if alias not in item)
                item.extend(alias for alias in LOCAL_ALIASES.get(title, {}).get(item[0], []) if alias not in item)
            if title in ANIMAL_TOPICS or title == 'Kể tên một loại trái cây':
                from game.consumers import normalize
                from collections import defaultdict
                existing = {normalize(alias, True) for item in expanded for alias in item}
                proposals = defaultdict(dict)
                for index, item in enumerate(expanded):
                    for name in tuple(item):
                        variants = []
                        if title in ANIMAL_TOPICS and not name.casefold().startswith('con '):
                            variants.append('Con ' + name.lower())
                        if title == BIRDS and not name.casefold().startswith('con '):
                            bird_name = name[5:] if name.casefold().startswith('chim ') else 'Chim ' + name.lower()
                            variants.extend([bird_name, 'Con ' + bird_name.lower()])
                        if title == 'Kể tên một loại trái cây' and not name.casefold().startswith(('quả ', 'trái ')):
                            variants.extend(['Quả ' + name.lower(), 'Trái ' + name.lower()])
                        for variant in variants:
                            key = normalize(variant, True)
                            if key not in existing:
                                proposals[key][index] = variant
                # Không tự chọn một nghĩa nếu cách viết có nhiều chủ thể.
                for candidates in proposals.values():
                    if len(candidates) == 1:
                        index, variant = next(iter(candidates.items()))
                        expanded[index].append(variant)
            Topic.objects.update_or_create(title=title, defaults={'answers': expanded})
        self.stdout.write(self.style.SUCCESS(f'Đã nạp {len(TOPICS)} chủ đề.'))
