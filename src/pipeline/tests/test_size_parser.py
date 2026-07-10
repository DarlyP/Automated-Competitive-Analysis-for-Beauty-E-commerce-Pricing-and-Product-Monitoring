from src.size_parser import parse_size_and_pack

def test_size_parser_whitelist():
    res = parse_size_and_pack("10 ml")
    assert res["size_value"] == 10.0
    assert res["size_unit"] == "ml"
    
def test_size_parser_negative():
    # Should not pick up arbitrary words
    res = parse_size_and_pack("Aeris Beauté x Bubah Alfian 2.0 Merlot Brush Set")
    assert res["size_value"] is None
    
    res2 = parse_size_and_pack("Revlon Colorsilk 30 Dark Brown")
    assert res2["size_value"] is None

def test_spf_size_parser():
    res = parse_size_and_pack("SPF 50 PA++++ 30ml")
    assert res["size_value"] == 30.0
    assert res["size_unit"] == "ml"
    
    res2 = parse_size_and_pack("Brightening Pads 130 gr")
    assert res2["size_value"] == 130.0
    assert res2["size_unit"] == "g"
    
    res3 = parse_size_and_pack("Cushion 21W Linen 15Gr")
    assert res3["size_value"] == 15.0
    assert res3["size_unit"] == "g"
    
    res4 = parse_size_and_pack("Shade W03 Goddess 50Ml")
    assert res4["size_value"] == 50.0
    assert res4["size_unit"] == "ml"

def test_multi_component_parser():
    res = parse_size_and_pack("1pc + 20g")
    assert res["package_count"] == 1
    assert res["size_value"] == 20.0
    assert res["size_unit"] == "g"
    
    res2 = parse_size_and_pack("2 x 6 ml")
    assert res2["package_count"] == 2
    assert res2["size_value"] == 6.0
    assert res2["size_unit"] == "ml"
    assert res2["net_content_value"] == 12.0
    assert res2["net_content_unit"] == "ml"
    
    res3 = parse_size_and_pack("2X6ml")
    assert res3["package_count"] == 2
    assert res3["size_value"] == 6.0
    assert res3["size_unit"] == "ml"
    assert res3["net_content_value"] == 12.0
    assert res3["net_content_unit"] == "ml"

def test_semantic_business_sizes():
    # Example A
    res = parse_size_and_pack("Komix Herbal Original 6 sachet x 15ml")
    assert res["package_count"] == 6
    assert res["package_unit"] == "sachets"
    assert res["content_per_unit_value"] == 15.0
    assert res["content_per_unit_unit"] == "ml"
    assert res["net_content_value"] == 90.0
    assert res["net_content_unit"] == "ml"

    # Example B
    res2 = parse_size_and_pack("NEOGEN BP GAUZE PEEL 10'S LEMON 10X9,5ML")
    assert res2["package_count"] == 10
    assert res2["content_per_unit_value"] == 9.5
    assert res2["content_per_unit_unit"] == "ml"
    assert res2["net_content_value"] == 95.0
    assert res2["net_content_unit"] == "ml"
    
    # Example C
    res3 = parse_size_and_pack("LANBENA Eye Patches 14'S / 7 Pairs")
    assert res3["package_count"] == 14
    assert res3["package_unit"] == "patches"
    assert res3["equivalent_pair_count"] == 7

    # Example D
    res4 = parse_size_and_pack("Peptides Eye Patches 60'S / 30 Pairs")
    assert res4["package_count"] == 60
    assert res4["package_unit"] == "patches"
    assert res4["equivalent_pair_count"] == 30
    
    # Example E
    res5 = parse_size_and_pack("Krill Oil 1000mg 50'S")
    assert res5["dose_strength_value"] == 1000.0
    assert res5["dose_strength_unit"] == "mg"
    assert res5["package_count"] == 50
    assert res5["package_unit"] == "pcs" # 50's resolves to pcs initially if capsule word is not there
    assert res5["net_content_value"] is None # Don't aggregate
    assert res5["size_value"] is None # Dose is not cosmetic size
    
    # Example F
    res6 = parse_size_and_pack("Vitamin B6 Tablet 30'S")
    assert res6["package_count"] == 30
    assert res6["package_unit"] == "pcs"
    assert res6["size_value"] is None # "6" shouldn't be parsed

    # Defect 9 regression: implicit shouldn't multiply
    res7 = parse_size_and_pack("Something 18'S ... 130ML")
    assert res7["size_parse_rule"] == "IMPLICIT_MULTI_COMPONENT"
    assert res7["package_count"] == 18
    assert res7["size_value"] == 130.0
    assert res7["net_content_value"] == 130.0 # NOT 2340.0
    assert res7["content_per_unit_value"] is None # Defect 8 C
    
    # Defect 8 regression
    res8 = parse_size_and_pack("500Mg - 30 Softgels")
    assert res8["size_parse_rule"] == "DOSE_AND_COUNT"
    assert res8["package_count"] == 30
    assert res8["package_unit"] == "softgels"
    assert res8["dose_strength_value"] == 500.0
    assert res8["size_value"] is None
    
    res9 = parse_size_and_pack("NATURES HEALTH - Krill Oil 500mg Softgel 30'S")
    assert res9["size_parse_rule"] == "DOSE_AND_COUNT"
    assert res9["package_count"] == 30
    assert res9["package_unit"] == "softgels"
    assert res9["dose_strength_value"] == 500.0
    assert res9["size_value"] is None

