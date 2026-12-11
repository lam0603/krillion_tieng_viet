"""Các đáp án bổ sung được đối chiếu với nguồn công khai.

Đô thị gồm cả tên quen thuộc của thành phố trước sắp xếp hành chính;
không khẳng định tất cả hiện là đơn vị hành chính cấp tỉnh.
Nguồn: https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/4/614-ttg.signed.pdf#page=18
https://xaydungchinhsach.chinhphu.vn/toan-van-quy-hoach-tinh-nghe-an-thoi-ky-2021-2030-tam-nhin-den-nam-2050-119240113075807265.htm
https://oceanexplorer.noaa.gov/ocean-fact/coral-animal/
https://oceanservice.noaa.gov/facts/sponge.html
"""

CITY_TOPIC = 'Kể tên một tỉnh hoặc thành phố của Việt Nam'
WATER_TOPIC = 'Kể tên một con vật sống dưới nước'

# Tên đô thị được tính riêng với tên tỉnh; các cách gọi cùng một nơi
# được gộp thành một đáp án để không thể dùng lại trong cùng lượt chơi.
CITIES = [
    'Vinh', 'Nha Trang', 'Đà Lạt', 'Buôn Ma Thuột', 'Quy Nhơn',
    'Tuy Hòa', 'Pleiku', 'Kon Tum', 'Gia Nghĩa', 'Bảo Lộc',
    'Phan Thiết', 'Tam Kỳ', 'Hội An', 'Phan Rang',
]

VERIFIED_ADDITIONS = {
    CITY_TOPIC: [f'{city}|Thành phố {city}|TP {city}' for city in CITIES],
    WATER_TOPIC: [
        'Cá|Con cá|Loài cá',
        'San hô|Con san hô',
        'Hải miên|Bọt biển|Động vật bọt biển',
    ],
}

VERIFIED_ALIASES = {
    WATER_TOPIC: {
        'Bạch tuộc': ['Con bạch tuộc'], 'Mực': ['Con mực'],
        'Sứa': ['Con sứa', 'Sứa biển'], 'Tôm': ['Con tôm'],
        'Cua': ['Con cua'], 'Ghẹ': ['Con ghẹ'], 'Ốc': ['Con ốc'],
        'Sò': ['Con sò'], 'Hến': ['Con hến'], 'Trai': ['Con trai'],
        'Sao biển': ['Con sao biển'], 'Hải mã': ['Con hải mã'],
        'Hải cẩu': ['Con hải cẩu'], 'Rùa biển': ['Con rùa biển'],
        'Cá heo': ['Con cá heo'], 'Cá voi': ['Con cá voi'],
        'Cá mập': ['Con cá mập'], 'Cá chép': ['Con cá chép'],
    },
}
