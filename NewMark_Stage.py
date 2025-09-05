import pylablib as pll
pll.par['devices/dlls/arcus_performax']="C:\Program Files (x86)\Arcus Technology\Drivers, Libraries, Source\Performax USB v4.01"
from pylablib.devices import Arcus #apparently Arcus is the same stage also sold under Newmark

Arcus.list_usb_performax_devices()