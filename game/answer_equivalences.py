"""Đáp án đã từng được lưu ở hai vị trí nhưng cùng chỉ một thứ.

Giữ các vị trí cũ để phòng đã bắt đầu không bị sai chỉ số.
"""

EQUIVALENT_NAMES = (
    ('Đàn kèn melodica', 'Kèn melodica'),
    ('Vỏ gối', 'Áo gối'),
    ('Húng lủi', 'Rau húng lủi'),
    ('Húng chanh', 'Lá húng chanh'),
    ('Tàu cá', 'Tàu đánh cá'),
    ('Cột sống', 'Xương sống'),
    ('Nước cam', 'Nước cam ép'),
    # Cả hai tên cùng chỉ Falco peregrinus (cắt lớn).
    ('Chim ưng peregrine', 'Chim cắt lớn'),
    ('Xương quai xanh', 'Xương đòn'),
    ('Hoa đồng tiền', 'Hoa cúc đồng tiền'),
    ('Chạy nước rút', 'Chạy cự ly ngắn'),
    ('Cá thần tiên', 'Cá cảnh ông tiên'),
)


def answer_canonical_indices(answers):
    """Map each original index to the first index in its equivalent group."""
    result = list(range(len(answers)))
    by_name = {aliases[0].casefold(): i for i, aliases in enumerate(answers) if aliases}
    for names in EQUIVALENT_NAMES:
        indexes = [by_name[name.casefold()] for name in names if name.casefold() in by_name]
        if len(indexes) > 1:
            first = min(indexes)
            for index in indexes:
                result[index] = first
    return result
