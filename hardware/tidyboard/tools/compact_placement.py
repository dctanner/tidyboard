"""Opposite-face interlock. All values mm, carrier/USB source axes unchanged.
KiCad transform order is optional local LR flip, rotation, translation."""
placements={'carrier':(0,0,0),'usb-argo':(0,0,0),'battery':(298,243,180),
            'rail5':(161,169,-90),'guard':(174,175,0),'servo12':(148,130,-90),'servo':(78,36,0)}
flipped={'rail5','guard'}
outline=[(121.6,87.8),(136.4,87.8),(136.4,68.325),(178,68.325),(178,87.8),(177.5,87.8),(177.5,115.5),(208.5,115.5),(208.5,130),(263,130),(263,207.35),(174.5,207.35),(174.5,213.5),(113.5,213.5),(113.5,175),(117.5,175),(117.5,129.5),(121.6,129.5)]
bridge=[(138,68.5),(162,68.5),(162,130),(155,144),(147,144),(145,123),(138,123)]
