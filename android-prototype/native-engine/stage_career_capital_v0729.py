"""Transform the stock profile creation script for the private career archive.

The archive builder must apply TRANSFORMS and ENTRIES to the verified stock
patch1.bfs. Existing profiles follow the separate ProfileLoad path.
"""
import hashlib

PATH = 'data/scripts/profilesmenu.bed'
ENTRY = (5, 962106, 16934, 4109, 0x0c85d95b)
SOURCE_SHA256 = '815881eace3983bf040b922719a48f2a99a4f507ec36ea40edac14b068efe9d6'
OLD = b'local function CreateNewProfile()\r\n\r\n\tPlayerProfile:StartCareer()\r\n\tCupManager:Clear()'
NEW = b'local function CreateNewProfile()\r\n\r\n\tPlayerProfile:StartCareer()\r\n\tPlayerProfile:SetMoney(7000) -- New career starting capital.\r\n\tCupManager:Clear()'
# The PC binding is a no-op. The read-only overlay bridge recognizes its tagged
# two-number message and leaves the stock binding and confirmation untouched.
PROFILE_DELETE_EDITS = (
    (b'local function SetHelpButtons(select,del)\r\n',
     b'local function SetHelpButtons(select,del)\r\n\tstate.profile_delete_allowed = del == true\r\n'),
    (b'function menu_profiles.starthide(self)\r\n\tSave.SetSaveDevicePoll(false)\r\n',
     b'''function menu_profiles.starthide(self)\r
\tSave.SetSaveDevicePoll(false)\r
\tstate.profile_delete_allowed = false\r
\tstate.profile_delete_visible = false\r
\tSave.SetSaveDevicePoll(0, 6617112)\r
'''),
    (b'\t\tnew_profile.goingtodelete=true\r\n',
     b'''\t\tstate.profile_delete_allowed = false\r
\t\tstate.profile_delete_visible = false\r
\t\tSave.SetSaveDevicePoll(0, 6617112)\r
\t\tnew_profile.goingtodelete=true\r
'''),
    (b'function menu_profiles.update(self, time)\r\n',
     b'''function menu_profiles.update(self, time)\r
\tlocal canDelete = state.profile_delete_allowed == true and new_profile ~= nil\r
\t\tand not new_profile.goingtodelete and not GUI:IsMenuAnimating()\r
\t\tand not GUI:IsConfirmationDialogActive()\r
\tif canDelete ~= state.profile_delete_visible then\r
\t\tstate.profile_delete_visible = canDelete\r
\t\tSave.SetSaveDevicePoll(canDelete and 1 or 0, 6617112)\r
\tend\r
'''),
)


def transform_script(data):
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256 or data.count(OLD) != 1:
        raise ValueError('unexpected source profile creation script')
    data = data.replace(OLD, NEW, 1)
    for before, after in PROFILE_DELETE_EDITS:
        if data.count(before) != 1:
            raise ValueError('unexpected source profile deletion controls')
        data = data.replace(before, after, 1)
    return data


ENTRIES = {PATH: ENTRY}
TRANSFORMS = {PATH: transform_script}
