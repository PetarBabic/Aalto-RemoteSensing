import math
import re
import matplotlib.pyplot as plt

elv = {
    'spring': 38.61,
    'summer': 50.50,
    'fall': 22.75
}

DN = {
    'A': {
        'tm3': {
            'spring': 12
        },
        'tm4': {
            'spring': 8
        },
        'band4': {
            'summer': 6095,
            'fall': 5632
        },
        'band5': {
            'summer': 5688,
            'fall': 5293
        }
    },
    'B': {
        'tm3': {
            'spring': 14
        },
        'tm4': {
            'spring': 30
        },
        'band4': {
            'summer': 6622,
            'fall': 5740
        },
        'band5': {
            'summer': 13439,
            'fall': 8686
        }
    },
    'C': {
        'tm3': {
            'spring': 27
        },
        'tm4': {
            'spring': 47
        },
        'band4': {
            'summer': 7942,
            'fall': 6100
        },
        'band5': {
            'summer': 22106,
            'fall': 9100
        }
    }
}

cal_data = {
    'tm3': {
        'M_l': 1.043976,
        'A_l': -2.21,
        'esun': 1536
    },
    'tm4': {
        'M_l': 0.876024,
        'A_l': -2.39,
        'esun': 1031
    },
    'spring': 1.00409
}

def read_metadata(file, data, band):
    string = ''
    if data == 'distance':
        string = 'EARTH_SUN_DISTANCE'
    else:
        if data == 'm_l':
            string = 'RADIANCE_MULT_BAND_'
        elif data == 'a_l':
            string = 'RADIANCE_ADD_BAND_'
        elif data == 'm_p':
            string = 'REFLECTANCE_MULT_BAND_'
        elif data == 'a_p':
            string = 'REFLECTANCE_ADD_BAND_'

        string = string + str(band)

    with open(file, 'r') as fp:
        lines = fp.readlines()
        for row in lines:
            word = 'Line 3'  # String to search for
            if row.find(string) != -1:
                return float(row.split(' = ')[1].split('\\')[0])
    
files = {
    'fall': 'FALL_LC81890172015280LGN00_MTL.txt',
    'summer': 'SUMMER_LC81890172015184LGN00_MTL.txt'
}

print(read_metadata(files['fall'], 'm_l', 5))

def calc_radiance(DN, gain, offset):
    return DN * gain + offset

def calc_toa_landsat5(radiance, earth_sun_distance, esun, angle):
    return (math.pi * radiance * earth_sun_distance ** 2)/(esun * math.sin(angle * math.pi / 180))

def calc_toa_landsat8(dn, gain, offset, angle):
    return calc_radiance(dn, gain, offset) / math.sin(angle * math.pi / 180)

toa_val = {
    # band 4
    # tm 3
    'red': {
        'A': [],
        'B': [],
        'C': []
    },
    # band 5
    # tm 4
    'nir': {
        'A': [],
        'B': [],
        'C': []
    }
}

for pixel, bands in DN.items():
    print(f'Target: {pixel}')
    for bands, season in bands.items():
        print(f'\tSatellite band: {bands}')
        if bands == 'tm3' or bands == 'tm4':
            gain = cal_data[bands]['M_l']
            offset = cal_data[bands]['A_l']
            for season, dn in season.items():
                radiance = calc_radiance(dn, gain, offset)
                toa = calc_toa_landsat5(radiance, cal_data[season], cal_data[bands]['esun'], elv[season])

                if bands == 'tm3':
                    toa_val['red'][pixel].append([season, toa])
                if bands == 'tm4':
                    toa_val['nir'][pixel].append([season, toa])

                print(f'\t\tSesaon: {season}\n\t\tRadiance: {radiance:.4f}\n\t\tTOA: {toa:.4f}')
        else:
            for season, dn in season.items():
                gain1 = read_metadata(files[season], 'm_l', re.findall('[0-9]', bands)[0])
                gain2 = read_metadata(files[season], 'm_p', re.findall('[0-9]', bands)[0])
                offset1 = read_metadata(files[season], 'a_l', re.findall('[0-9]', bands)[0])
                offset2 = read_metadata(files[season], 'a_p', re.findall('[0-9]', bands)[0])

                radiance = calc_radiance(dn, gain1, offset1)
                toa = calc_toa_landsat8(dn, gain2, offset2, elv[season])

                if bands == 'band4':
                    toa_val['red'][pixel].append([season, toa])
                if bands == 'band5':
                    toa_val['nir'][pixel].append([season, toa])

                print(f'\t\tSesaon: {season}\n\t\tRadiance: {radiance:.4f}\n\t\tTOA: {toa:.4f}')

fig, axes = plt.subplots(1, 2, sharey=True)

for ax, (band, pixels) in zip(axes, toa_val.items()):
    for pixel, values in pixels.items():
        dates = [item[0] for item in values]
        reflectances = [item[1] for item in values]

        ax.plot(dates, reflectances, marker='o', label=f'Pixel {pixel}')

    ax.set_title(f'{band.upper()} TOA Reflectance')
    ax.set_xlabel('Season')
    ax.set_ylabel('TOA Reflectance')
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.5)

plt.tight_layout()
plt.show()