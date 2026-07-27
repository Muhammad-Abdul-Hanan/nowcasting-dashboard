from satpy import Scene

scn = Scene(reader='seviri_l1b_native', filenames=[
    r"E:\Internhip Data\Assignment 5\nowcasting-dashboard\data\msg\MSG4-SEVI-MSG15-0100-NA-20260719000000.000000000Z-NA.nat"
])
print(scn.available_dataset_names())