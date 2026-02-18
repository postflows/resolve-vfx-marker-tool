# ================================================
# VFX Marker Tool
# Part of PostFlows toolkit for DaVinci Resolve
# https://github.com/postflows
# ================================================

"""
VFX Marker Tool v1.2
Adapted from Clip Markers Tool v1.3 by Sergey Knyazkov
Purpose: Manual addition of VFX markers in DaVinci Resolve with Netflix naming conventions for VFX shots.

DESCRIPTION:
This script provides a tool for manually adding VFX markers on the DaVinci Resolve timeline, adhering to Netflix’s naming convention for VFX shots (e.g., AGM_104_TCC_XXXX, where XXXX is a four-digit shot number). It features a graphical user interface (GUI) for easy configuration and flexible numbering modes to manage markers efficiently.

KEY FEATURES:
- Adds markers at the current playhead position with customizable names, colors, and notes.
- Supports three numbering modes:
  * Sequential: Adds the next available number with a step of 10 (e.g., 0010, 0020, 0030...).
  * Intermediate: Inserts a number between existing markers with a step of 5 (e.g., 0015 between 0010 and 0020) or 1 if a conflict occurs.
  * Renumber All: Resets and renumbers all markers on the timeline with a step of 10, maintaining their order by frame position.
- Allows customization of the marker name prefix (default: AGM_104_TCC_).
- Supports 16 standard DaVinci Resolve marker colors (Blue, Cyan, Green, Yellow, Red, Pink, Purple, Fuchsia, Rose, Lavender, Sky, Mint, Lemon, Sand, Cocoa, Cream).
- Includes a note field for adding descriptive text to markers, visible in DaVinci Resolve.
- Displays status updates with frame numbers and timecodes relative to the timeline’s start timecode.
- Uses the SMPTE timecode conversion library for accurate frame-to-timecode and timecode-to-frame conversions, including drop-frame support for 29.97 fps.

USAGE INSTRUCTIONS:
1. Launch the Script:
   - Open DaVinci Resolve (Studio version 19.1 or higher).
   - Run the script via the DaVinci Resolve Script Editor or an external Python environment configured for DaVinci Resolve.

2. Configure the Interface:
   - **Template**: Enter the prefix for marker names (e.g., AGM_104_TCC_). The default is AGM_104_TCC_, followed by a four-digit number (e.g., 0010).
   - **Color**: Select a marker color from the dropdown list (e.g., Blue, Green, Red).
   - **Mode**: Choose a numbering mode from the dropdown:
     * Sequential: Adds the next number in sequence (e.g., 0040 after 0030).
     * Intermediate: Inserts a number between existing markers (e.g., 0015 between 0010 and 0020).
     * Renumber All: Deletes all existing markers with the current template prefix and renumbers them starting from 0010 with a step of 10.
   - **Marker Note**: Enter any notes or comments for the marker (e.g., "VFX shot for explosion"). This text will be visible in DaVinci Resolve’s marker details.

3. Add a Marker:
   - Position the playhead on the timeline where you want to add a marker.
   - Click the "Add Marker" button to create a marker with the specified settings.
   - The status bar will update with the marker’s name, frame number, and timecode relative to the timeline’s start.

4. Check the Timeline:
   - Verify that the marker appears at the correct position with the specified name, color, and note.
   - Use DaVinci Resolve’s marker tools to view or edit the note and other details.

TROUBLESHOOTING AND LIMITATIONS:
- Ensure the timeline is open and active in DaVinci Resolve before running the script. An error will occur if no timeline is selected.
- The script assumes marker names follow the format [Template][Four-Digit Number] (e.g., AGM_104_TCC_0010). Inconsistent naming may cause errors in numbering.
- Drop-frame timecode is supported for 29.97 fps using the SMPTE conversion library, but verify accuracy for non-standard frame rates or complex timecode configurations.
- The script operates only on the current timeline and does not affect other timelines or projects.
- If intermediate numbering conflicts occur (e.g., no available number between existing markers), the script currently displays a status message. Future updates could include a dialog for manual input.

DEPENDENCIES:
- Requires DaVinci Resolve Studio version 19.1 or higher for full compatibility.
- No external Python modules are required; uses only built-in DaVinci Resolve API and UI.Dispatcher.

AUTHOR:
Adapted by xAI (Grok 3) based on Clip Markers Tool v1.3 by Sergey Knyazkov (sergey.kniazkov@gmail.com).

NOTES:
- Uses 4-digit padding for shot numbers (e.g., AGM_104_TCC_0010) as per Netflix standard.
- To change padding (e.g., 3 digits or 5 digits), modify the formatting in functions `get_next_sequential_number`, 
  `get_intermediate_number`, and `renumber_all` from `f"{template}{number:04d}"` to `f"{template}{number:03d}"` 
  (for 3 digits) or `f"{template}{number:05d}"` (for 5 digits). Update `get_existing_numbers` to handle the new format.
- Uses SMPTE class for accurate timecode-frame conversions (including drop-frame support).
"""


ui = fu.UIManager
dispatcher = bmd.UIDispatcher(ui)
# Resolve API: use global resolve (injected when run from Resolve Script Editor)
resolve = getattr(__import__('__main__'), 'resolve', None)
if not resolve:
    print("Error: Resolve API is not available. Run this script from DaVinci Resolve.")
    exit()
project = resolve.GetProjectManager().GetCurrentProject()
timeline = project.GetCurrentTimeline()


winID = 'VFXMarkerToolWindow'
addMarkerID = 'AddMarkerButton'
statusID = 'StatusLabel'


PRIMARY_COLOR = "#c0c0c0"
BORDER_COLOR = "#3a6ea5"
TEXT_COLOR = "#ebebeb"
WARNING_COLOR = "#FF6B6B"

SECTION_HEADER_STYLE = f"""
    QLabel {{
        color: {TEXT_COLOR};  
        font-size: 1px;
        font-weight: bold;
        padding: 10px 0;
    }}
"""
START_LOGO_CSS = """
    QLabel {
        color: #62b6cb;
        font-size: 18px;
        font-weight: bold;
        letter-spacing: 1px;
        font-family: 'Futura';
    }
    QLabel:!enabled {
        color: rgb(150, 150, 150);
    }
"""

END_LOGO_CSS = """
    QLabel {
        color: rgb(255, 255, 255);
        font-size: 18px;
        font-weight: bold;
        letter-spacing: 1px;
        font-family: 'Futura';
    }
    QLabel:!enabled {
        color: rgb(150, 150, 150);
    }
"""
COMBOBOX_STYLE = f"""
    QComboBox {{
        border: 1px solid {BORDER_COLOR};
        border-radius: 4px;
        padding: 4px 8px;
        color: {TEXT_COLOR};
        background-color: #2d2d2d;
        min-height: 24px;
        font-size: 12px;
        min-width: 100px;
    }}
    QComboBox::drop-down {{
        border: 0px;
        width: 20px;
    }}
    QComboBox::down-arrow {{
        width: 12px;
        height: 12px;
        background: {PRIMARY_COLOR};
    }}
    QComboBox QAbstractItemView {{
        border: 1px solid {BORDER_COLOR};
        background-color: #2d2d2d;
        color: {TEXT_COLOR};
        selection-background-color: {PRIMARY_COLOR};
    }}
"""

PRIMARY_ACTION_BUTTON_STYLE = f"""
    QPushButton {{
        border: 1px solid #2C6E49;
        border-radius: 14px;
        background-color: #4C956C;
        color: #FFFFFF;
        min-height: 30px;
        font-size: 16px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        border: 1px solid {PRIMARY_COLOR};
        background-color: #61B15A;
    }}
"""

STATUS_LABEL_STYLE = f"""
    QLabel {{
        color: {TEXT_COLOR};
        font-size: 11px;
        font-weight: bold;
        padding: 5px 0;
    }}
"""

LINEEDIT_STYLE = f"""
    QLineEdit {{
        color: {TEXT_COLOR};
        background-color: #2d2d2d;
        border: 1px solid {BORDER_COLOR};
        border-radius: 4px;
        padding: 4px;
    }}
"""

AVAILABLE_MARKER_COLORS = ['Blue', 'Cyan', 'Green', 'Yellow', 'Red', 'Pink', 'Purple', 'Fuchsia', 'Rose', 'Lavender', 'Sky', 'Mint', 'Lemon', 'Sand', 'Cocoa', 'Cream']
NUMERATION_MODES = ['Sequential', 'Intermediate', 'Renumber All']

# SMPTE class for timecode and frame conversion
class SMPTE(object):
    '''Frames to SMPTE timecode converter and reverse.'''

    def __init__(self):
        self.fps = 24
        self.df = False

    def getframes(self, tc):
        '''Converts SMPTE timecode to frame count.'''

        if int(tc[9:]) > self.fps:
            raise ValueError('SMPTE timecode to frame rate mismatch.', tc, self.fps)

        hours = int(tc[:2])
        minutes = int(tc[3:5])
        seconds = int(tc[6:8])
        frames = int(tc[9:])

        totalMinutes = int(60 * hours + minutes)

        # Drop frame calculation using the Duncan/Heidelberger method.
        if self.df:
            dropFrames = int(round(self.fps * 0.066666))
            timeBase = int(round(self.fps))

            hourFrames = int(timeBase * 60 * 60)
            minuteFrames = int(timeBase * 60)

            frm = int(((hourFrames * hours) + (minuteFrames * minutes) + (timeBase * seconds) + frames) - (dropFrames * (totalMinutes - (totalMinutes // 10))))
        # Non drop frame calculation.
        else:
            self.fps = int(round(self.fps))
            frm = int((totalMinutes * 60 + seconds) * self.fps + frames)

        return frm

    def gettc(self, frames):
        '''Converts frame count to SMPTE timecode.'''

        frames = abs(frames)

        # Drop frame calculation using the Duncan/Heidelberger method.
        if self.df:
            spacer = ':'
            spacer2 = ';'

            dropFrames = int(round(self.fps * 0.066666))
            framesPerHour = int(round(self.fps * 3600))
            framesPer24Hours = framesPerHour * 24
            framesPer10Minutes = int(round(self.fps * 600))
            framesPerMinute = int(round(self.fps) * 60 - dropFrames)

            frames = frames % framesPer24Hours

            d = frames // framesPer10Minutes
            m = frames % framesPer10Minutes

            if m > dropFrames:
                frames = frames + (dropFrames * 9 * d) + dropFrames * ((m - dropFrames) // framesPerMinute)
            else:
                frames = frames + dropFrames * 9 * d

            frRound = int(round(self.fps))
            hr = int(frames // frRound // 60 // 60)
            mn = int((frames // frRound // 60) % 60)
            sc = int((frames // frRound) % 60)
            fr = int(frames % frRound)
        # Non drop frame calculation.
        else:
            self.fps = int(round(self.fps))
            spacer = ':'
            spacer2 = spacer

            frHour = self.fps * 3600
            frMin = self.fps * 60

            hr = int(frames // frHour)
            mn = int((frames - hr * frHour) // frMin)
            sc = int((frames - hr * frHour - mn * frMin) // self.fps)
            fr = int(round(frames - hr * frHour - mn * frMin - sc * self.fps))

        # Return SMPTE timecode string.
        return (
            str(hr).zfill(2) + spacer +
            str(mn).zfill(2) + spacer +
            str(sc).zfill(2) + spacer2 +
            str(fr).zfill(2)
        )

# Interface
win = ui.FindWindow(winID)
if win:
    win.Show()
    win.Raise()
    exit()

layout = ui.VGroup({
    'ID': 'root',
    'Spacing': 5,
}, [

    ui.HGroup({
        'Spacing': 10
    }, [
        ui.Label({
            'Text': 'VFX',
            'StyleSheet': START_LOGO_CSS,
            'Weight': 0
        }),
        ui.Label({            
            'Text': 'Marker Tool',
            'Weight': 0,
            'StyleSheet': END_LOGO_CSS
        })
    ]),
    ui.HGroup({
        'Spacing': 10
    }, [
        ui.Label({
            'Text': 'Template:',
            'StyleSheet': STATUS_LABEL_STYLE,
            'Weight': 0.3
        }),
        ui.LineEdit({
            'ID': 'templateInput',
            'Text': 'showID_episode_scene_',
            'Weight': 0.7,
            'StyleSheet': LINEEDIT_STYLE
        })
    ]),
    ui.HGroup({
        'Spacing': 10
    }, [
        ui.Label({
            'Text': 'Color:',
            'StyleSheet': STATUS_LABEL_STYLE,
            'Weight': 0.3
        }),
        ui.ComboBox({
            'ID': 'colorCombo',
            'StyleSheet': COMBOBOX_STYLE,
            'Weight': 0.7
        })
    ]),
    ui.HGroup({
        'Spacing': 10
    }, [
        ui.Label({
            'Text': 'Mode:',
            'StyleSheet': STATUS_LABEL_STYLE,
            'Weight': 0.3
        }),
        ui.ComboBox({
            'ID': 'modeCombo',
            'StyleSheet': COMBOBOX_STYLE,
            'Weight': 0.7
        })
    ]),
    ui.HGroup({
        'Spacing': 10
    }, [
        ui.Label({
            'Text': 'Marker Note:',
            'StyleSheet': STATUS_LABEL_STYLE,
            'Weight': 0.3
        }),
        ui.LineEdit({
            'ID': 'markerNote',
            'Text': '',
            'Weight': 0.7,
            'PlaceholderText': "Add marker note",
            'StyleSheet': LINEEDIT_STYLE
        })
    ]),
    ui.VGap(10),
    ui.Button({
        'ID': addMarkerID,
        'Text': 'Add Marker',
        'StyleSheet': PRIMARY_ACTION_BUTTON_STYLE
    }),
    ui.Label({
        'ID': statusID,
        'Text': 'Ready',
        'StyleSheet': STATUS_LABEL_STYLE
    })
])

# Functions
def get_existing_numbers():
    """Get list of shot numbers from existing markers"""
    markers = timeline.GetMarkers()
    numbers = []
    template = win.GetItems()['templateInput'].Text
    print(f"Template: {template}")  
    for frame, marker in markers.items():
        name = marker['name']
        print(f"Marker name: {name}")  
        if name.startswith(template):
            try:
                number = int(name[len(template):])
                numbers.append(number)
            except ValueError:
                print(f"Error parsing number from {name}")
                pass
    return sorted(numbers)

def get_next_sequential_number(existing_numbers):
    """Generate next number with step of 10"""
    if not existing_numbers:
        return 10
    return existing_numbers[-1] + 10

def get_intermediate_number(frame, existing_markers):
    """Generate intermediate number with step of 5"""
    markers = existing_markers
    frames = sorted(markers.keys())
    print(f"Frames sorted: {frames}")
    for i, marker_frame in enumerate(frames):
        if marker_frame > frame:
            prev_frame = frames[i-1] if i > 0 else None
            next_frame = marker_frame
            break
    else:
        prev_frame = frames[-1] if frames else None
        next_frame = None

    template = win.GetItems()['templateInput'].Text
    
    if prev_frame:
        try:
            prev_number = int(markers[prev_frame]['name'][len(template):])
        except (KeyError, ValueError):
            print(f"Error extracting prev_number from {markers[prev_frame]['name']}")
            prev_number = 10  
    else:
        prev_number = 10  

    
    if next_frame:
        try:
            next_number = int(markers[next_frame]['name'][len(template):])
        except (KeyError, ValueError):
            print(f"Error extracting next_number from {markers[next_frame]['name']}")
            next_number = prev_number + 10
    else:
        next_number = prev_number + 10

    print(f"Frame: {frame}, Prev frame: {prev_frame}, Next frame: {next_frame}")
    print(f"Prev number: {prev_number}, Next number: {next_number}")

    if next_number - prev_number > 5:
        return prev_number + 5
    elif next_number - prev_number > 1:
        return prev_number + 1
    else:
        return None  

def renumber_all(frame, note=None):
    """Renumber all markers with step of 10, preserving notes, and return new marker name"""
    markers = timeline.GetMarkers()
    template = win.GetItems()['templateInput'].Text
    color = win.GetItems()['colorCombo'].CurrentText
    
    # Collect existing markers and their data (frames, names, notes)
    marker_list = []
    for f, m in markers.items():
        if m['name'].startswith(template):
            marker_list.append((f, m['name'], m.get('note', '')))  # Сохраняем кадр, имя и примечание
    # Добавить новый маркер с временным именем и примечанием
    marker_list.append((frame, f"{template}TEMP", note))  # Use temporary name
    marker_list.sort(key=lambda x: x[0])  # Sort by frame

    # Delete old markers
    for old_frame in markers:
        timeline.DeleteMarkerAtFrame(old_frame)

    # Add new markers with unique numbers and preserved notes
    new_marker_name = None  # Variable to hold new marker name
    for i, (new_frame, name, marker_note) in enumerate(marker_list):
        number = (i + 1) * 10
        new_name = f"{template}{number:04d}"  # Формируем уникальное имя с шагом 10
        if name == f"{template}TEMP":  # If this is the new marker, save its final name
            new_marker_name = new_name
        timeline.AddMarker(new_frame, color, new_name, marker_note or "", 1)  # Preserve note
        print(f"Renumbered: {new_name} at frame {new_frame} with note: {marker_note or 'None'}")

    return new_marker_name  # Return new marker name

def add_vfx_marker(ev):
    """Add marker at current position"""
    if not timeline:
        win.GetItems()[statusID].Text = "Error: No timeline open"
        win.GetItems()[statusID].StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для ошибки
        return

    win_items = win.GetItems()
    template = win_items['templateInput'].Text
    color = win_items['colorCombo'].CurrentText
    mode = win_items['modeCombo'].CurrentText
    note = win_items['markerNote'].Text  # Получаем текст примечания
    status_label = win_items[statusID]

    # Get current timecode and frame rate
    current_timecode = timeline.GetCurrentTimecode()
    fps_str = timeline.GetSetting("timelineFrameRate")
    if not fps_str:
        fps_str = project.GetSetting("timelineFrameRate")
    if fps_str and "/" in str(fps_str):
        try:
            from fractions import Fraction
            frame_rate = float(Fraction(fps_str))
        except (ValueError, ZeroDivisionError):
            frame_rate = 24.0
    else:
        frame_rate = float(fps_str or 24)
    is_drop_frame = timeline.GetSetting("timecodeDropFrame") == "DropFrame"   # Check for drop-frame

    # Create SMPTE instance for conversions
    smpte = SMPTE()
    smpte.fps = frame_rate
    smpte.df = is_drop_frame

    # Convert current timecode to frames
    current_frame = smpte.getframes(current_timecode)

    # Get timeline start frame and timecode
    start_timecode = timeline.GetStartTimecode() or "00:00:00:00"
    start_frames = smpte.getframes(start_timecode)
    adjusted_frame = current_frame - start_frames  # Account for timeline offset

    print(f"Current timecode: {current_timecode}, Frame rate: {frame_rate}, Is drop-frame: {is_drop_frame}")
    print(f"Start timecode: {start_timecode}, Start frame: {start_frames}")
    print(f"Current frame (raw): {current_frame}, Adjusted frame: {adjusted_frame}")

    # Check for existing marker
    markers = timeline.GetMarkers()
    if adjusted_frame in markers and mode != "Renumber All":
        status_label.Text = f"Marker already exists at frame {int(adjusted_frame)}"
        status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для ошибки
        return

    # Generate name
    existing_numbers = get_existing_numbers()
    if mode == "Sequential":
        number = get_next_sequential_number(existing_numbers)
        name = f"{template}{number:04d}"
        timeline.AddMarker(adjusted_frame, color, name, note, 1)
    elif mode == "Intermediate":
        number = get_intermediate_number(adjusted_frame, markers)
        if number is None:
            status_label.Text = "Conflict in Intermediate mode. Manual input needed."
            status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для ошибки
            return
        name = f"{template}{number:04d}"
        timeline.AddMarker(adjusted_frame, color, name, note, 1)
    elif mode == "Renumber All":
        name = renumber_all(adjusted_frame, note)  # Получаем окончательное имя нового маркера
        if name is None:
            status_label.Text = "Error: Could not determine new marker name"
            status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для ошибки
            return
    else:
        status_label.Text = "Unknown mode"
        status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для ошибки
        return

    # Update status and restore default style
    timecode_str = smpte.gettc(adjusted_frame + start_frames)  # Add start timecode offset
    relative_frame = 0  # Frame number relative to timeline start (always 0 at start)
    if adjusted_frame > 0:
        relative_frame = adjusted_frame  # Frame number relative to timeline start
    status_label.Text = f"Added {name} at frame {int(relative_frame)} ({timecode_str})"
    status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # White text for normal status
    print(f"Added {name} at frame {int(relative_frame)} ({timecode_str})")
    
# Initialize UI
win = dispatcher.AddWindow({
    'ID': winID,
    'WindowTitle': 'VFX Marker Tool',
    'FixedSize': (370, 300),  # Увеличиваем высоту для нового поля
    'BackgroundColor': (0.12, 0.12, 0.12)
}, layout)

win_items = win.GetItems()
for color in AVAILABLE_MARKER_COLORS:
    win_items['colorCombo'].AddItem(color)
win_items['colorCombo'].CurrentText = "Blue"

for mode in NUMERATION_MODES:
    win_items['modeCombo'].AddItem(mode)
win_items['modeCombo'].CurrentText = "Sequential"

# Mode combo change handler
def on_mode_changed(ev):
    mode = win_items['modeCombo'].CurrentText
    status_label = win_items[statusID]
    if mode == "Renumber All":
        status_label.Text = "WARNING: Renumber All Markers!"
        status_label.StyleSheet = f"QLabel {{ color: {WARNING_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Красный текст для предупреждения
    else:
        status_label.Text = "Ready"
        status_label.StyleSheet = f"QLabel {{ color: {TEXT_COLOR}; {STATUS_LABEL_STYLE[7:]} }}"  # Белый текст для других режимов

win.On['modeCombo'].CurrentIndexChanged = on_mode_changed

win.On[addMarkerID].Clicked = add_vfx_marker
win.On[winID].Close = dispatcher.ExitLoop

win.Show()
dispatcher.RunLoop()