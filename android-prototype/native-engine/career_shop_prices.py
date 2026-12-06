"""Adjust career purchases and halve the stock garage sale proceeds."""
from hashlib import sha256

SPECS = {
    'data/scripts/careercarshop.bed': ('5109dba308177e319104c937eed15eaaee98be3feb9f25da9f2e22deb31b5002', [
        (b'local value=Garage:GetCarValue(car)', b'local value=math.floor(Garage:GetCarValue(car)*110/100)', 1),
    ]),
    'data/scripts/carselectiongenericmenu.bed': ('39434c24f29e03562182737dbd061065ee9a71144852d098b17799b789a14231', [
        (b'local value=Garage:GetCarValue(index)', b'local value=math.floor(Garage:GetCarValue(index)*110/100)', 1),
    ]),
    'data/scripts/garage.bed': ('54c0f7ab95c531c7810c6ec94b02151dbbf226d2deee2d848b3fcc33c03721bc', [
        (b'local value=Garage:GetCarValue(car_idx)\r\n\t\tw:SetTitle(MONEY(value))',
         b'local value=Garage:GetCarValue(car_idx)\r\n\t\tif menu and menu.shop_mode then value=math.floor(value*110/100) end\r\n\t\tw:SetTitle(MONEY(value))', 1),
        (b'w:SetTitle(MONEY(car_value/2))', b'w:SetTitle(MONEY(math.floor(car_value/4)))', 1),
        (b'w:SetTitle(MONEY(upgrade_value/2))', b'w:SetTitle(MONEY(math.floor(total_value/4)-math.floor(car_value/4)))', 1),
        (b'w:SetTitle(MONEY(total_value/2))', b'w:SetTitle(MONEY(math.floor(total_value/4)))', 1),
        (b'PlayerProfile:AddMoney(total_value/2)', b'PlayerProfile:AddMoney(math.floor(total_value/4))', 1),
    ]),
    'data/scripts/upgrademenu.bed': ('cd97d7691484eedefd3441a6c6fa163512302a0e445dcf5c43a82bcd6932fe31', [
        (b'w:SetTitle(MONEY(upgrade.Price[Garage:GetCarClass(PlayerProfile:GetActiveCar())]))',
         b'w:SetTitle(MONEY(math.floor(upgrade.Price[Garage:GetCarClass(PlayerProfile:GetActiveCar())]*115/100)))', 1),
        (b'PlayerProfile:SubtractMoneyUpgrades(price)', b'PlayerProfile:SubtractMoneyUpgrades(math.floor(price*115/100))', 1),
        (b'PlayerProfile:EnoughMoney(upgrade.Price[Garage:GetCarClass(PlayerProfile:GetActiveCar())])',
         b'PlayerProfile:EnoughMoney(math.floor(upgrade.Price[Garage:GetCarClass(PlayerProfile:GetActiveCar())]*115/100))', 1),
    ]),
}

def transform(name, data):
    expected, changes = SPECS[name]
    if sha256(data).hexdigest() != expected:
        raise ValueError('unexpected stock script: ' + name)
    for before, after, count in changes:
        if data.count(before) != count or after in data:
            raise ValueError('unexpected shop price anchor: ' + name)
        data = data.replace(before, after, count)
    return data

# Each callable accepts only the bytes of its corresponding stock archive entry.
TRANSFORMS = {name: (lambda data, name=name: transform(name, data)) for name in SPECS}
