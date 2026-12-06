"""Exact stock UC suspension endpoint transfer for the v0.7.14 loader.

Pure source transformation: caller stages the generated source and manifests.
32 same-name, same-type fields are applied to 40 player and 31 AI car records;
three UC-only compression fields have no established FO2 counterpart. Values
are compact IEEE-754 database words; the input hash and runtime stock-word
comparison reject different generated code or car data. FO2 interpolation and
upgrade fractions remain intact. A private resolved record leaves shared loader
state unchanged, including if interpolation is interrupted.
"""
import struct
import re
from hashlib import sha256

INPUT_SHA256 = "fcae545fa1ed452dfa0154d7bf062da55f5db3102530b57b380a60d8607e4016"
FO2_DB_SHA256 = "8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2"
UC_DB_SHA256 = "c53f135909b437b5d27cc6fb1f696c59e83c0d4c785cf7aeea0aff889910f54e"
UC_ZOOM_DB_SHA256 = "36fae3a717f1f97f8fa8e2d8119fd7e7b7e58a1ad5fb7c9abb94d3bf8f7b7720"

# Fields follow the exact FO2 loader order. Float pairs are endpoints.
FIELDS = (
    'FrontIndependent',
    'FrontMinLength',
    'FrontMaxLength',
    'FrontRestLength',
    'FrontDefaultCompression',
    'FrontBumpDamp',
    'FrontReboundDamp',
    'FrontBumperLength',
    'FrontBumperConst',
    'FrontBumperRestitution',
    'FrontRollbarStiffness',
    'FrontCamberAngle',
    'FrontCamberChangeUp',
    'FrontCamberChangeDown',
    'FrontCamberChangeIn',
    'FrontCamberChangeOut',
    'RearIndependent',
    'RearMinLength',
    'RearMaxLength',
    'RearRestLength',
    'RearDefaultCompression',
    'RearBumpDamp',
    'RearReboundDamp',
    'RearBumperLength',
    'RearBumperConst',
    'RearBumperRestitution',
    'RearRollbarStiffness',
    'RearCamberAngle',
    'RearCamberChangeUp',
    'RearCamberChangeDown',
    'RearCamberChangeIn',
    'RearCamberChangeOut',
)

# FO2 stock input; keys are FlatOut2.Cars.Car indexes.
STOCK = {
    0: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.28999999165534973, 0.27000001072883606),  # FrontRestLength
        (0.09000000357627869, 0.07000000029802322),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.5, 0.5),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.15000000596046448),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3199999928474426, 0.30000001192092896),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.5, 0.5),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.15000000596046448),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    1: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.33000001311302185, 0.30000001192092896),  # FrontRestLength
        (0.09000000357627869, 0.05999999865889549),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3700000047683716, 0.3400000035762787),  # RearRestLength
        (0.12999999523162842, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    2: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3499999940395355, 0.3199999928474426),  # FrontRestLength
        (0.10000000149011612, 0.07000000029802322),  # FrontDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # FrontBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3799999952316284, 0.3499999940395355),  # RearRestLength
        (0.12999999523162842, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    3: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3700000047683716, 0.3499999940395355),  # FrontRestLength
        (0.11999999731779099, 0.10000000149011612),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3700000047683716, 0.3499999940395355),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    4: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.5299999713897705, 0.5),  # FrontRestLength
        (0.12999999523162842, 0.10000000149011612),  # FrontDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.30000001192092896, 0.3149999976158142),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.5299999713897705, 0.5),  # RearRestLength
        (0.12999999523162842, 0.10000000149011612),  # RearDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # RearBumpDamp
        (0.800000011920929, 0.800000011920929),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.30000001192092896, 0.3149999976158142),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    5: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6000000238418579, 0.6499999761581421),  # FrontMaxLength
        (0.27000001072883606, 0.25999999046325684),  # FrontRestLength
        (0.07000000029802322, 0.05999999865889549),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20999999344348907, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6000000238418579, 0.6499999761581421),  # RearMaxLength
        (0.30000001192092896, 0.30000001192092896),  # RearRestLength
        (0.10000000149011612, 0.07999999821186066),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20999999344348907, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    6: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.30000001192092896, 0.27000001072883606),  # FrontRestLength
        (0.10000000149011612, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.10000000149011612, 0.15000000596046448),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3100000023841858, 0.2800000011920929),  # RearRestLength
        (0.10999999940395355, 0.07999999821186066),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.800000011920929, 0.800000011920929),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.10000000149011612, 0.15000000596046448),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    7: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.30000001192092896, 0.2800000011920929),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # FrontBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3199999928474426, 0.30000001192092896),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # RearBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    8: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3400000035762787, 0.3199999928474426),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.36000001430511475, 0.3400000035762787),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    9: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25, 0.23000000417232513),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.11999999731779099, 0.15000000596046448),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.27000001072883606, 0.25),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # RearBumpDamp
        (0.75, 0.75),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.11999999731779099, 0.15000000596046448),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    10: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25, 0.2199999988079071),  # FrontRestLength
        (0.10000000149011612, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.699999988079071, 0.699999988079071),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.25),  # RearRestLength
        (0.12999999523162842, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    11: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.28999999165534973, 0.27000001072883606),  # FrontRestLength
        (0.11999999731779099, 0.10000000149011612),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.28999999165534973, 0.27000001072883606),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    12: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3700000047683716, 0.3499999940395355),  # FrontRestLength
        (0.09000000357627869, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3700000047683716, 0.3499999940395355),  # RearRestLength
        (0.09000000357627869, 0.07000000029802322),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    13: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.2800000011920929, 0.27000001072883606),  # FrontRestLength
        (0.07999999821186066, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3100000023841858, 0.30000001192092896),  # RearRestLength
        (0.10999999940395355, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    14: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.2800000011920929, 0.27000001072883606),  # FrontRestLength
        (0.07999999821186066, 0.07000000029802322),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.5, 0.5),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.27000001072883606),  # RearRestLength
        (0.07999999821186066, 0.07000000029802322),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.5, 0.5),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    15: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25, 0.2199999988079071),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.30000001192092896, 0.27000001072883606),  # RearRestLength
        (0.10000000149011612, 0.07000000029802322),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    16: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3400000035762787, 0.3199999928474426),  # FrontRestLength
        (0.11999999731779099, 0.10000000149011612),  # FrontDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3400000035762787, 0.3199999928474426),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    17: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3700000047683716, 0.3499999940395355),  # FrontRestLength
        (0.11999999731779099, 0.10000000149011612),  # FrontDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # FrontBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3700000047683716, 0.3499999940395355),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # RearBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    18: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.2199999988079071),  # FrontRestLength
        (0.09000000357627869, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.27000001072883606, 0.25),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.15000000596046448, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    19: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3199999928474426, 0.3100000023841858),  # FrontRestLength
        (0.07000000029802322, 0.05999999865889549),  # FrontDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # FrontBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3400000035762787, 0.33000001311302185),  # RearRestLength
        (0.09000000357627869, 0.07999999821186066),  # RearDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # RearBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    20: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.23000000417232513),  # FrontRestLength
        (0.07999999821186066, 0.07000000029802322),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25999999046325684, 0.25),  # RearRestLength
        (0.10000000149011612, 0.09000000357627869),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    21: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25999999046325684, 0.25),  # FrontRestLength
        (0.10000000149011612, 0.09000000357627869),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.5, 0.5),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.27000001072883606),  # RearRestLength
        (0.11999999731779099, 0.10999999940395355),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.5, 0.5),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    22: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.28999999165534973, 0.2800000011920929),  # FrontRestLength
        (0.05999999865889549, 0.05000000074505806),  # FrontDefaultCompression
        (0.44999998807907104, 0.44999998807907104),  # FrontBumpDamp
        (0.6499999761581421, 0.6499999761581421),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.30000001192092896, 0.28999999165534973),  # RearRestLength
        (0.07000000029802322, 0.05999999865889549),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    23: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.23999999463558197),  # FrontRestLength
        (0.07999999821186066, 0.07999999821186066),  # FrontDefaultCompression
        (0.5, 0.5400000214576721),  # FrontBumpDamp
        (0.699999988079071, 0.7400000095367432),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25999999046325684, 0.25999999046325684),  # RearRestLength
        (0.10000000149011612, 0.10000000149011612),  # RearDefaultCompression
        (0.5, 0.5400000214576721),  # RearBumpDamp
        (0.699999988079071, 0.7400000095367432),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    24: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25999999046325684, 0.23999999463558197),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.5, 0.5),  # FrontBumpDamp
        (0.699999988079071, 0.699999988079071),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.10000000149011612, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.25999999046325684),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.5, 0.5),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.10000000149011612, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    25: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.18000000715255737, 0.17000000178813934),  # FrontRestLength
        (0.05999999865889549, 0.05000000074505806),  # FrontDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25, 0.23999999463558197),  # RearRestLength
        (0.07999999821186066, 0.07000000029802322),  # RearDefaultCompression
        (0.3499999940395355, 0.3499999940395355),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    26: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25999999046325684, 0.23999999463558197),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.5, 0.5),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.10000000149011612, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.25999999046325684),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.5, 0.5),  # RearBumpDamp
        (0.800000011920929, 0.800000011920929),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.10000000149011612, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    27: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25999999046325684, 0.23999999463558197),  # FrontRestLength
        (0.10000000149011612, 0.07999999821186066),  # FrontDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.2800000011920929, 0.25999999046325684),  # RearRestLength
        (0.11999999731779099, 0.10000000149011612),  # RearDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # RearBumpDamp
        (0.800000011920929, 0.800000011920929),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    28: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.23000000417232513),  # FrontRestLength
        (0.07999999821186066, 0.07000000029802322),  # FrontDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # FrontBumpDamp
        (0.800000011920929, 0.800000011920929),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.23999999463558197, 0.23000000417232513),  # RearRestLength
        (0.07999999821186066, 0.07000000029802322),  # RearDefaultCompression
        (0.6000000238418579, 0.6000000238418579),  # RearBumpDamp
        (0.800000011920929, 0.800000011920929),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    29: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23000000417232513, 0.2199999988079071),  # FrontRestLength
        (0.07000000029802322, 0.05999999865889549),  # FrontDefaultCompression
        (0.5, 0.5),  # FrontBumpDamp
        (0.699999988079071, 0.699999988079071),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25, 0.23999999463558197),  # RearRestLength
        (0.09000000357627869, 0.07999999821186066),  # RearDefaultCompression
        (0.5, 0.5),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    30: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23000000417232513, 0.2199999988079071),  # FrontRestLength
        (0.07000000029802322, 0.05999999865889549),  # FrontDefaultCompression
        (0.5, 0.5),  # FrontBumpDamp
        (0.699999988079071, 0.699999988079071),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.2849999964237213),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25, 0.23999999463558197),  # RearRestLength
        (0.09000000357627869, 0.07999999821186066),  # RearDefaultCompression
        (0.5, 0.5),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.2849999964237213),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    31: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.27000001072883606, 0.25999999046325684),  # FrontRestLength
        (0.07000000029802322, 0.05999999865889549),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.27000001072883606, 0.25999999046325684),  # RearRestLength
        (0.07000000029802322, 0.05999999865889549),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    32: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.23499999940395355),  # FrontRestLength
        (0.07999999821186066, 0.07500000298023224),  # FrontDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25999999046325684, 0.2549999952316284),  # RearRestLength
        (0.10000000149011612, 0.0949999988079071),  # RearDefaultCompression
        (0.4000000059604645, 0.4000000059604645),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    33: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3100000023841858, 0.30000001192092896),  # FrontRestLength
        (0.09000000357627869, 0.07999999821186066),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3100000023841858, 0.30000001192092896),  # RearRestLength
        (0.09000000357627869, 0.07999999821186066),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    39: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.30000001192092896, 0.30000001192092896),  # FrontRestLength
        (0.10000000149011612, 0.10000000149011612),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.30000001192092896, 0.30000001192092896),  # RearRestLength
        (0.10000000149011612, 0.10000000149011612),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    40: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.25, 0.25),  # FrontRestLength
        (0.05000000074505806, 0.05000000074505806),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25, 0.25),  # RearRestLength
        (0.05000000074505806, 0.05000000074505806),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    41: (
        1,  # FrontIndependent
        (0.15000000596046448, 0.15000000596046448),  # FrontMinLength
        (0.800000011920929, 0.800000011920929),  # FrontMaxLength
        (0.3199999928474426, 0.3199999928474426),  # FrontRestLength
        (0.07000000029802322, 0.07000000029802322),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.15000000596046448, 0.15000000596046448),  # RearMinLength
        (0.800000011920929, 0.800000011920929),  # RearMaxLength
        (0.3499999940395355, 0.3499999940395355),  # RearRestLength
        (0.10000000149011612, 0.10000000149011612),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.30000001192092896, 0.30000001192092896),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    42: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.3499999940395355, 0.3499999940395355),  # FrontRestLength
        (0.15000000596046448, 0.15000000596046448),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.25, 0.25),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.3499999940395355, 0.3499999940395355),  # RearRestLength
        (0.15000000596046448, 0.15000000596046448),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.25, 0.25),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    43: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.23999999463558197, 0.23999999463558197),  # FrontRestLength
        (0.07999999821186066, 0.07999999821186066),  # FrontDefaultCompression
        (0.5, 0.5),  # FrontBumpDamp
        (0.699999988079071, 0.699999988079071),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.25999999046325684, 0.25999999046325684),  # RearRestLength
        (0.10000000149011612, 0.10000000149011612),  # RearDefaultCompression
        (0.5, 0.5),  # RearBumpDamp
        (0.699999988079071, 0.699999988079071),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.20000000298023224, 0.20000000298023224),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
    44: (
        1,  # FrontIndependent
        (0.0, 0.0),  # FrontMinLength
        (0.6499999761581421, 0.6499999761581421),  # FrontMaxLength
        (0.44999998807907104, 0.44999998807907104),  # FrontRestLength
        (0.05000000074505806, 0.05000000074505806),  # FrontDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # FrontBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # FrontReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # FrontBumperLength
        (0.0, 0.0),  # FrontBumperConst
        (0.0, 0.0),  # FrontBumperRestitution
        (0.4000000059604645, 0.4000000059604645),  # FrontRollbarStiffness
        (1.0, 1.0),  # FrontCamberAngle
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeUp
        (0.20000000298023224, 0.20000000298023224),  # FrontCamberChangeDown
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeIn
        (0.03999999910593033, 0.03999999910593033),  # FrontCamberChangeOut
        1,  # RearIndependent
        (0.0, 0.0),  # RearMinLength
        (0.6499999761581421, 0.6499999761581421),  # RearMaxLength
        (0.44999998807907104, 0.44999998807907104),  # RearRestLength
        (0.05000000074505806, 0.05000000074505806),  # RearDefaultCompression
        (0.30000001192092896, 0.30000001192092896),  # RearBumpDamp
        (0.6000000238418579, 0.6000000238418579),  # RearReboundDamp
        (0.029999999329447746, 0.029999999329447746),  # RearBumperLength
        (0.0, 0.0),  # RearBumperConst
        (0.0, 0.0),  # RearBumperRestitution
        (0.4000000059604645, 0.4000000059604645),  # RearRollbarStiffness
        (-1.0, -1.0),  # RearCamberAngle
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeUp
        (0.699999988079071, 0.699999988079071),  # RearCamberChangeDown
        (0.0, 0.0),  # RearCamberChangeIn
        (0.0, 0.0),  # RearCamberChangeOut
    ),
}

# UC values that differ from the corresponding FO2 stock endpoint.
# Shared role profiles are stored once.
UC_DIFFS = {
    0: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5600000023841858, 0.5600000023841858),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.10000000149011612, 0.10000000149011612),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.10000000149011612, 0.10000000149011612),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    1: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.699999988079071, 0.699999988079071),
        'FrontRestLength': (0.3499999940395355, 0.3499999940395355),
        'FrontDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6600000262260437, 0.6600000262260437),
        'RearRestLength': (0.33000001311302185, 0.33000001311302185),
        'RearDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    2: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.7200000286102295, 0.7200000286102295),
        'FrontRestLength': (0.36000001430511475, 0.36000001430511475),
        'FrontDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.15000000596046448, 0.15000000596046448),
        'FrontCamberChangeUp': (6.199999809265137, 6.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.7599999904632568, 0.7599999904632568),
        'RearRestLength': (0.3799999952316284, 0.3799999952316284),
        'RearDefaultCompression': (0.12999999523162842, 0.12999999523162842),
        'RearBumpDamp': (0.5, 0.5),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.15000000596046448, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    3: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.7400000095367432, 0.7400000095367432),
        'FrontRestLength': (0.3499999940395355, 0.3499999940395355),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.7400000095367432, 0.7400000095367432),
        'RearRestLength': (0.3499999940395355, 0.3499999940395355),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    4: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (1.2000000476837158, 1.2000000476837158),
        'FrontRestLength': (0.6000000238418579, 0.6000000238418579),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontRollbarStiffness': (0.30000001192092896, 0.5),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (1.2000000476837158, 1.2000000476837158),
        'RearRestLength': (0.6000000238418579, 0.6000000238418579),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearRollbarStiffness': (0.30000001192092896, 0.5),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    5: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6200000047683716, 0.6200000047683716),
        'FrontRestLength': (0.3100000023841858, 0.3100000023841858),
        'FrontDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'FrontBumpDamp': (0.5, 0.5),
        'FrontReboundDamp': (0.800000011920929, 0.800000011920929),
        'FrontRollbarStiffness': (0.10000000149011612, 0.20000000298023224),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6200000047683716, 0.6200000047683716),
        'RearRestLength': (0.3100000023841858, 0.3100000023841858),
        'RearDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'RearBumpDamp': (0.5, 0.5),
        'RearReboundDamp': (0.800000011920929, 0.800000011920929),
        'RearRollbarStiffness': (0.10000000149011612, 0.20000000298023224),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    6: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6200000047683716, 0.6200000047683716),
        'FrontRestLength': (0.3100000023841858, 0.3100000023841858),
        'FrontDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'FrontRollbarStiffness': (0.10000000149011612, 0.20000000298023224),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6200000047683716, 0.6200000047683716),
        'RearRestLength': (0.3100000023841858, 0.3100000023841858),
        'RearDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'RearRollbarStiffness': (0.10000000149011612, 0.20000000298023224),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    7: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6399999856948853, 0.6399999856948853),
        'FrontRestLength': (0.3199999928474426, 0.3199999928474426),
        'FrontDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6399999856948853, 0.6399999856948853),
        'RearRestLength': (0.3199999928474426, 0.3199999928474426),
        'RearDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    8: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6000000238418579, 0.6000000238418579),
        'FrontRestLength': (0.30000001192092896, 0.30000001192092896),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.3499999940395355),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6600000262260437, 0.6600000262260437),
        'RearRestLength': (0.3100000023841858, 0.3100000023841858),
        'RearDefaultCompression': (0.10999999940395355, 0.10999999940395355),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.3499999940395355),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    9: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6000000238418579, 0.6000000238418579),
        'FrontRestLength': (0.30000001192092896, 0.30000001192092896),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.15000000596046448, 0.30000001192092896),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6000000238418579, 0.6000000238418579),
        'RearRestLength': (0.30000001192092896, 0.30000001192092896),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.15000000596046448, 0.30000001192092896),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    10: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.46000000834465027, 0.46000000834465027),
        'FrontRestLength': (0.23000000417232513, 0.23000000417232513),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5, 0.5),
        'RearRestLength': (0.25, 0.25),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.0, -5.0),
    },
    11: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5, 0.5),
        'FrontRestLength': (0.25, 0.25),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.10000000149011612, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5, 0.5),
        'RearRestLength': (0.25, 0.25),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.10000000149011612, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    12: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5, 0.5),
        'FrontRestLength': (0.25, 0.25),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.12999999523162842, 0.12999999523162842),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    13: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5400000214576721, 0.5400000214576721),
        'FrontRestLength': (0.27000001072883606, 0.27000001072883606),
        'FrontDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5400000214576721, 0.5400000214576721),
        'RearRestLength': (0.27000001072883606, 0.27000001072883606),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    14: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.699999988079071, 0.699999988079071),
        'FrontRestLength': (0.3499999940395355, 0.3499999940395355),
        'FrontDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'FrontCamberChangeDown': (0.05000000074505806, 0.20000000298023224),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.699999988079071, 0.699999988079071),
        'RearRestLength': (0.3499999940395355, 0.3499999940395355),
        'RearDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'RearRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    15: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6000000238418579, 0.6000000238418579),
        'FrontRestLength': (0.30000001192092896, 0.30000001192092896),
        'FrontDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6000000238418579, 0.6000000238418579),
        'RearRestLength': (0.30000001192092896, 0.30000001192092896),
        'RearDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    16: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6000000238418579, 0.6000000238418579),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.6499999761581421, 0.6499999761581421),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (6.199999809265137, 6.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6000000238418579, 0.6000000238418579),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-6.699999809265137, -6.699999809265137),
    },
    17: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.10000000149011612, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearRollbarStiffness': (0.10000000149011612, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    18: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4000000059604645, 0.4000000059604645),
        'FrontRestLength': (0.20000000298023224, 0.20000000298023224),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5400000214576721, 0.5400000214576721),
        'RearRestLength': (0.27000001072883606, 0.27000001072883606),
        'RearDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    19: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6399999856948853, 0.6399999856948853),
        'RearRestLength': (0.30000001192092896, 0.30000001192092896),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    20: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5600000023841858, 0.5600000023841858),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    21: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5, 0.5),
        'RearRestLength': (0.25, 0.25),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    22: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6600000262260437, 0.6600000262260437),
        'FrontRestLength': (0.33000001311302185, 0.33000001311302185),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6600000262260437, 0.6600000262260437),
        'RearRestLength': (0.33000001311302185, 0.33000001311302185),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    23: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6200000047683716, 0.6200000047683716),
        'FrontRestLength': (0.3100000023841858, 0.3100000023841858),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6299999952316284, 0.6299999952316284),
        'RearRestLength': (0.33000001311302185, 0.33000001311302185),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    24: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.46000000834465027, 0.46000000834465027),
        'FrontRestLength': (0.23000000417232513, 0.23000000417232513),
        'FrontDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5199999809265137, 0.5199999809265137),
        'RearRestLength': (0.25999999046325684, 0.25999999046325684),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    25: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.46000000834465027, 0.46000000834465027),
        'FrontRestLength': (0.23000000417232513, 0.23000000417232513),
        'FrontDefaultCompression': (0.07000000029802322, 0.07000000029802322),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5199999809265137, 0.5199999809265137),
        'RearRestLength': (0.25999999046325684, 0.25999999046325684),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    26: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    27: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    28: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5199999809265137, 0.5199999809265137),
        'FrontRestLength': (0.25999999046325684, 0.25999999046325684),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (4.199999809265137, 4.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5199999809265137, 0.5199999809265137),
        'RearRestLength': (0.25999999046325684, 0.25999999046325684),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    29: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5199999809265137, 0.5199999809265137),
        'FrontRestLength': (0.25999999046325684, 0.25999999046325684),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (4.199999809265137, 4.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5199999809265137, 0.5199999809265137),
        'RearRestLength': (0.25999999046325684, 0.25999999046325684),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    30: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.550000011920929, 0.550000011920929),
        'FrontReboundDamp': (0.800000011920929, 0.800000011920929),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.550000011920929, 0.550000011920929),
        'RearReboundDamp': (0.800000011920929, 0.800000011920929),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, 0.699999988079071),
    },
    31: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, 0.699999988079071),
    },
    32: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5600000023841858, 0.5600000023841858),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'FrontBumpDamp': (0.550000011920929, 0.550000011920929),
        'FrontReboundDamp': (0.800000011920929, 0.800000011920929),
        'FrontRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.11999999731779099, 0.11999999731779099),
        'RearBumpDamp': (0.550000011920929, 0.550000011920929),
        'RearReboundDamp': (0.800000011920929, 0.800000011920929),
        'RearRollbarStiffness': (0.10000000149011612, 0.30000001192092896),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    33: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontRollbarStiffness': (0.10000000149011612, 0.10000000149011612),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5199999809265137, 0.5199999809265137),
        'RearRestLength': (0.25999999046325684, 0.25999999046325684),
        'RearDefaultCompression': (0.10000000149011612, 0.10000000149011612),
        'RearRollbarStiffness': (0.10000000149011612, 0.10000000149011612),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    34: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4000000059604645, 0.4000000059604645),
        'FrontRestLength': (0.20000000298023224, 0.20000000298023224),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.4000000059604645, 0.4000000059604645),
        'RearRestLength': (0.20000000298023224, 0.20000000298023224),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    35: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.03999999910593033, 0.03999999910593033),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.03999999910593033, 0.03999999910593033),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    36: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.550000011920929, 0.550000011920929),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5, 0.5),
        'RearRestLength': (0.25, 0.25),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.550000011920929, 0.550000011920929),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    37: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5, 0.5),
        'RearRestLength': (0.25, 0.25),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    38: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5600000023841858, 0.5600000023841858),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearReboundDamp': (0.6000000238418579, 0.6000000238418579),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    39: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearBumpDamp': (0.4000000059604645, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    40: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearBumpDamp': (0.4000000059604645, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    41: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontReboundDamp': (0.800000011920929, 0.800000011920929),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.4399999976158142, 0.4399999976158142),
        'RearRestLength': (0.2199999988079071, 0.2199999988079071),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearReboundDamp': (0.800000011920929, 0.800000011920929),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    42: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.4399999976158142, 0.4399999976158142),
        'RearRestLength': (0.2199999988079071, 0.2199999988079071),
        'RearDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    43: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (6.199999809265137, 6.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    44: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.4399999976158142, 0.4399999976158142),
        'FrontRestLength': (0.2199999988079071, 0.2199999988079071),
        'FrontDefaultCompression': (0.05999999865889549, 0.05999999865889549),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (6.199999809265137, 6.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    45: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.5, 0.5),
        'FrontReboundDamp': (0.800000011920929, 0.800000011920929),
        'FrontRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.5, 0.5),
        'RearReboundDamp': (0.800000011920929, 0.800000011920929),
        'RearRollbarStiffness': (0.05000000074505806, 0.15000000596046448),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    46: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'FrontRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.30000001192092896, 0.30000001192092896),
        'RearRollbarStiffness': (0.05000000074505806, 0.05000000074505806),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    47: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRestLength': (0.23999999463558197, 0.23999999463558197),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.05000000074505806, 0.25),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.47999998927116394, 0.47999998927116394),
        'RearRestLength': (0.23999999463558197, 0.23999999463558197),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.05000000074505806, 0.25),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    48: {
        'FrontMaxLength': (0.6000000238418579, 0.6000000238418579),
        'RearMaxLength': (0.6000000238418579, 0.6000000238418579),
    },
    49: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.5600000023841858, 0.5600000023841858),
        'FrontRestLength': (0.2800000011920929, 0.2800000011920929),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.5, 0.5),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.5600000023841858, 0.5600000023841858),
        'RearRestLength': (0.2800000011920929, 0.2800000011920929),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.5, 0.5),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
    },
    50: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.6600000262260437, 0.6600000262260437),
        'FrontRestLength': (0.33000001311302185, 0.33000001311302185),
        'FrontDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'FrontBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'FrontReboundDamp': (0.699999988079071, 0.699999988079071),
        'FrontRollbarStiffness': (0.20000000298023224, 0.20000000298023224),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.6600000262260437, 0.6600000262260437),
        'RearRestLength': (0.33000001311302185, 0.33000001311302185),
        'RearDefaultCompression': (0.07999999821186066, 0.07999999821186066),
        'RearBumpDamp': (0.4000000059604645, 0.4000000059604645),
        'RearReboundDamp': (0.699999988079071, 0.699999988079071),
        'RearRollbarStiffness': (0.20000000298023224, 0.20000000298023224),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
    },
    51: {
        'FrontMaxLength': (0.699999988079071, 0.699999988079071),
        'RearMaxLength': (0.699999988079071, 0.699999988079071),
    },
    52: {
        'FrontMaxLength': (0.47999998927116394, 0.47999998927116394),
        'FrontRollbarStiffness': (0.30000001192092896, 0.30000001192092896),
        'RearMaxLength': (0.3199999928474426, 0.3199999928474426),
        'RearRollbarStiffness': (0.30000001192092896, 0.30000001192092896),
    },
    53: {
        'FrontMinLength': (0.05000000074505806, 0.05000000074505806),
        'FrontMaxLength': (0.8999999761581421, 0.8999999761581421),
        'FrontCamberChangeUp': (5.199999809265137, 5.199999809265137),
        'FrontCamberChangeDown': (5.199999809265137, 5.199999809265137),
        'RearMinLength': (0.05000000074505806, 0.05000000074505806),
        'RearMaxLength': (0.8999999761581421, 0.8999999761581421),
        'RearCamberChangeUp': (-5.699999809265137, -5.699999809265137),
        'RearCamberChangeDown': (-5.699999809265137, -5.699999809265137),
    },
}

# (car index, participant type, UC differences profile)
ROLE_PROFILES = (
    (0, 1, 0),
    (0, 4, 0),
    (1, 1, 1),
    (1, 4, 1),
    (2, 1, 2),
    (2, 4, 2),
    (3, 1, 3),
    (3, 4, 3),
    (4, 1, 4),
    (4, 4, 4),
    (5, 1, 5),
    (5, 4, 6),
    (6, 1, 7),
    (6, 4, 7),
    (7, 1, 8),
    (7, 4, 8),
    (8, 1, 9),
    (8, 4, 9),
    (9, 1, 10),
    (9, 4, 10),
    (10, 1, 11),
    (10, 4, 12),
    (11, 1, 13),
    (11, 4, 13),
    (12, 1, 14),
    (12, 4, 14),
    (13, 1, 15),
    (13, 4, 15),
    (14, 1, 16),
    (14, 4, 16),
    (15, 1, 17),
    (15, 4, 18),
    (16, 1, 19),
    (16, 4, 19),
    (17, 1, 20),
    (17, 4, 20),
    (18, 1, 21),
    (18, 4, 21),
    (19, 1, 22),
    (19, 4, 23),
    (20, 1, 24),
    (20, 4, 25),
    (21, 1, 26),
    (21, 4, 27),
    (22, 1, 28),
    (22, 4, 29),
    (23, 1, 30),
    (23, 4, 31),
    (24, 1, 32),
    (24, 4, 33),
    (25, 1, 34),
    (26, 1, 35),
    (27, 1, 36),
    (27, 4, 37),
    (28, 1, 20),
    (28, 4, 38),
    (29, 1, 39),
    (29, 4, 40),
    (30, 1, 41),
    (30, 4, 42),
    (31, 1, 43),
    (31, 4, 44),
    (32, 1, 45),
    (32, 4, 46),
    (33, 1, 47),
    (39, 1, 48),
    (40, 1, 49),
    (41, 1, 50),
    (42, 1, 51),
    (43, 1, 52),
    (44, 1, 53),
)

def _words(value):
    if isinstance(value, int):
        return [value]
    return [int.from_bytes(struct.pack("<f", x), "little") for x in value]

def records():
    """Return fresh rows as car index, role, stock words and UC words."""
    result = []
    for index, role, profile in ROLE_PROFILES:
        base = dict(zip(FIELDS, STOCK[index]))
        uc = dict(base)
        uc.update(UC_DIFFS[profile])
        stock_words = [word for name in FIELDS for word in _words(base[name])]
        uc_words = [word for name in FIELDS for word in _words(uc[name])]
        result.append([index, role, stock_words, uc_words])
    return result

def injection_code():
    """Build a local resolved record without modifying guest memory."""
    rows = records()
    lines = [
        '    { /* Resolve UC suspension privately after the stock interpolation. */',
        '        static const struct { uint32_t index, role, stock[62], uc[62]; } rows[] = {',
    ]
    for index, role, stock, uc in rows:
        assert len(stock) == len(uc) == 62
        lines.append('            {%du, %du, {' % (index, role))
        for start in range(0, 62, 6):
            lines.append('                ' + ', '.join(
                '0x%08Xu' % x for x in stock[start:start + 6]) + ',')
        lines.append('            }, {')
        for start in range(0, 62, 6):
            lines.append('                ' + ', '.join(
                '0x%08Xu' % x for x in uc[start:start + 6]) + ',')
        lines.append('            }},')
    lines += [
        '        };',
        '        union { uint32_t u; float f; } suspension[32];',
        '        unsigned i, row;',
        '        const uint32_t owner = MEM32(esi + 0x463C);',
        '        for (i = 0; i < 32; ++i) {',
        '            suspension[i].u = MEM32(eax + 4u * i);',
        '        }',
        '        if (owner) {',
        '            for (row = 0; row < sizeof(rows) / sizeof(rows[0]); ++row) {',
        '                if (MEM32(owner + 0x340) != rows[row].index ||',
        '                    MEM32(owner + 0x36C) != rows[row].role) { continue; }',
        '                for (i = 0; i < 62; ++i) {',
        '                    if (MEM32(0x8DB618u + 4u * i) != rows[row].stock[i]) { break; }',
        '                }',
        '                if (i != 62) { break; }',
        '                for (i = 0; i < 32; ++i) {',
        '                    unsigned source = (i < 16) ? (i ? 2u * i - 1u : 0u)',
        '                                               : (i == 16 ? 31u : 2u * i - 2u);',
        '                    if (i == 0 || i == 16) {',
        '                        suspension[i].u = rows[row].uc[source];',
        '                    } else {',
        '                        union { uint32_t u; float f; } lo, hi, factor;',
        '                        volatile double difference, product;',
        '                        lo.u = rows[row].uc[source];',
        '                        hi.u = rows[row].uc[source + 1];',
        '                        factor.u = MEM32(owner + ((i == 10 || i == 26) ? 0x314u : 0x310u));',
        '                        difference = (double)hi.f - (double)lo.f;',
        '                        product = difference * (double)factor.f;',
        '                        suspension[i].f = (float)(product + (double)lo.f);',
        '                    }',
        '                }',
        '                break;',
        '            }',
        '        }',
    ]
    return '\n'.join(lines) + '\n'

START = '    eax = MEM32(esp + 0x9C); /* 0x00439ED7: mov eax, dword ptr [esp + 0x9c] */\n'
END = '    fp_push(*(float*)&MEM32(eax + 0x74)); /* 0x0043A036: fld dword ptr [eax + 0x74] */\n'


def update_vehicle_suspension(source: str) -> str:
    """Apply to pristine recomp_0077.c; fail closed on any source change."""
    if sha256(source.encode('utf-8')).hexdigest() != INPUT_SHA256:
        raise ValueError('Unexpected suspension initialization source')
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError('Unexpected suspension consumer')
    start = source.index(START) + len(START)
    end = source.index(END, start) + len(END)
    block = source[start:end]
    def float_read(match):
        offset = int(match.group(1), 16)
        assert offset % 4 == 0 and offset < 128
        return 'suspension[%d].f' % (offset // 4)
    def word_read(match):
        offset = int(match.group(1), 16)
        assert offset % 4 == 0 and offset < 128
        return 'suspension[%d].u' % (offset // 4)
    block, fpu1 = re.subn(r'\*\(float\*\)&MEM32\(eax \+ 0x([0-9A-F]+)\)', float_read, block)
    block, fpu2 = re.subn(r'\*\(float\*\)ADDR\(eax \+ 0x([0-9A-F]+)\)', float_read, block)
    block, integer = re.subn(r'MEM32\(eax \+ 0x([0-9A-F]+)\)', word_read, block)
    if (fpu1, fpu2, integer) != (6, 8, 16):
        raise ValueError('Unexpected suspension consumer reads: %r' % ((fpu1, fpu2, integer),))
    return source[:start] + injection_code() + block + '    }\n' + source[end:]
