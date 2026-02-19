-- ================================================
-- VFX Marker Tool
-- Part of PostFlows toolkit for DaVinci Resolve
-- https://github.com/postflows
-- ================================================
--
-- Manual VFX markers with Netflix-style naming (e.g. AGM_104_TCC_XXXX).
-- Modes: Sequential, Intermediate, Renumber All.
-- Adapted from Clip Markers Tool v1.3 by Sergey Knyazkov.
--
-- MIT License

local resolve = Resolve()
if not resolve then
    print("Error: Resolve API is not available. Run this script from DaVinci Resolve.")
    return
end

local projectManager = resolve:GetProjectManager()
local project = projectManager:GetCurrentProject()
if not project then
    print("Error: No project is open.")
    return
end

local timeline = project:GetCurrentTimeline()

local ui = fu.UIManager
local disp = bmd.UIDispatcher(ui)

local winID = "VFXMarkerToolWindow"
local addMarkerID = "AddMarkerButton"
local statusID = "StatusLabel"

local PRIMARY_COLOR = "#c0c0c0"
local BORDER_COLOR = "#3a6ea5"
local TEXT_COLOR = "#ebebeb"
local WARNING_COLOR = "#FF6B6B"

local SECTION_HEADER_STYLE = "QLabel { color: " .. TEXT_COLOR .. "; font-size: 1px; font-weight: bold; padding: 10px 0; }"
local START_LOGO_CSS = [[
    QLabel {
        color: #62b6cb;
        font-size: 18px;
        font-weight: bold;
        letter-spacing: 1px;
        font-family: 'Futura';
    }
    QLabel:!enabled { color: rgb(150, 150, 150); }
]]
local END_LOGO_CSS = [[
    QLabel {
        color: rgb(255, 255, 255);
        font-size: 18px;
        font-weight: bold;
        letter-spacing: 1px;
        font-family: 'Futura';
    }
    QLabel:!enabled { color: rgb(150, 150, 150); }
]]
local COMBOBOX_STYLE = [[
    QComboBox {
        border: 1px solid ]] .. BORDER_COLOR .. [[;
        border-radius: 4px;
        padding: 4px 8px;
        color: ]] .. TEXT_COLOR .. [[;
        background-color: #2d2d2d;
        min-height: 24px;
        font-size: 12px;
        min-width: 100px;
    }
    QComboBox::drop-down { border: 0px; width: 20px; }
    QComboBox::down-arrow { width: 12px; height: 12px; background: ]] .. PRIMARY_COLOR .. [[; }
    QComboBox QAbstractItemView {
        border: 1px solid ]] .. BORDER_COLOR .. [[;
        background-color: #2d2d2d;
        color: ]] .. TEXT_COLOR .. [[;
        selection-background-color: ]] .. PRIMARY_COLOR .. [[;
    }
]]
local PRIMARY_ACTION_BUTTON_STYLE = [[
    QPushButton {
        border: 1px solid #2C6E49;
        border-radius: 14px;
        background-color: #4C956C;
        color: #FFFFFF;
        min-height: 30px;
        font-size: 16px;
        font-weight: bold;
    }
    QPushButton:hover {
        border: 1px solid ]] .. PRIMARY_COLOR .. [[;
        background-color: #61B15A;
    }
]]
local STATUS_LABEL_STYLE = "QLabel { color: " .. TEXT_COLOR .. "; font-size: 11px; font-weight: bold; padding: 5px 0; }"
local LINEEDIT_STYLE = [[
    QLineEdit {
        color: ]] .. TEXT_COLOR .. [[;
        background-color: #2d2d2d;
        border: 1px solid ]] .. BORDER_COLOR .. [[;
        border-radius: 4px;
        padding: 4px;
    }
]]

local AVAILABLE_MARKER_COLORS = {"Blue", "Cyan", "Green", "Yellow", "Red", "Pink", "Purple", "Fuchsia", "Rose", "Lavender", "Sky", "Mint", "Lemon", "Sand", "Cocoa", "Cream"}
local NUMERATION_MODES = {"Sequential", "Intermediate", "Renumber All"}

-- SMPTE: frame <-> timecode conversion (including drop-frame)
local function smpte_getframes(tc, fps, df)
    if not tc or tc == "" then return 0 end
    local h, m, s, f = tc:match("^(%d%d):(%d%d):(%d%d)[:;](%d%d)$")
    if not h then return 0 end
    h = tonumber(h)
    m = tonumber(m)
    s = tonumber(s)
    f = tonumber(f)
    local totalMinutes = 60 * h + m
    fps = math.floor(fps + 0.5)
    if df then
        local dropFrames = math.floor(fps * 0.066666 + 0.5)
        local timeBase = math.floor(fps + 0.5)
        local hourFrames = timeBase * 60 * 60
        local minuteFrames = timeBase * 60
        return math.floor((hourFrames * h + minuteFrames * m + timeBase * s + f) - (dropFrames * (totalMinutes - math.floor(totalMinutes / 10))))
    else
        return math.floor((totalMinutes * 60 + s) * fps + f)
    end
end

local function smpte_gettc(frames, fps, df)
    frames = math.floor(math.abs(frames))
    fps = math.floor(fps + 0.5)
    local spacer, spacer2, hr, mn, sc, fr
    if df then
        spacer = ":"
        spacer2 = ";"
        local dropFrames = math.floor(fps * 0.066666 + 0.5)
        local framesPerHour = math.floor(fps * 3600 + 0.5)
        local framesPer24Hours = framesPerHour * 24
        local framesPer10Minutes = math.floor(fps * 600 + 0.5)
        local framesPerMinute = fps * 60 - dropFrames
        frames = frames % framesPer24Hours
        local d = math.floor(frames / framesPer10Minutes)
        local m = frames % framesPer10Minutes
        if m > dropFrames then
            frames = frames + (dropFrames * 9 * d) + dropFrames * math.floor((m - dropFrames) / framesPerMinute)
        else
            frames = frames + dropFrames * 9 * d
        end
        hr = math.floor(frames / fps / 60 / 60)
        mn = math.floor((frames / fps / 60) % 60)
        sc = math.floor((frames / fps) % 60)
        fr = math.floor(frames % fps)
    else
        spacer = ":"
        spacer2 = ":"
        local frHour = fps * 3600
        local frMin = fps * 60
        hr = math.floor(frames / frHour)
        mn = math.floor((frames - hr * frHour) / frMin)
        sc = math.floor((frames - hr * frHour - mn * frMin) / fps)
        fr = math.floor(frames - hr * frHour - mn * frMin - sc * fps + 0.5)
    end
    return string.format("%02d%s%02d%s%02d%s%02d", hr, spacer, mn, spacer, sc, spacer2, fr)
end

local function parse_fps(fpsStr)
    if not fpsStr or fpsStr == "" then return 24.0 end
    fpsStr = tostring(fpsStr)
    local a, b = fpsStr:match("^(%d+)/(%d+)$")
    if a and b then
        local n, d = tonumber(a), tonumber(b)
        if d and d ~= 0 then return n / d end
    end
    return tonumber(fpsStr) or 24.0
end

-- Find existing window
local existingWin = ui:FindWindow(winID)
if existingWin then
    existingWin:Show()
    existingWin:Raise()
    return
end

local layout = ui:VGroup(
    {ID = "root", Spacing = 5},
    {
        ui:HGroup({Spacing = 10}, {
            ui:Label({Text = "VFX", StyleSheet = START_LOGO_CSS, Weight = 0}),
            ui:Label({Text = "Marker Tool", Weight = 0, StyleSheet = END_LOGO_CSS})
        }),
        ui:HGroup({Spacing = 10}, {
            ui:Label({Text = "Template:", StyleSheet = STATUS_LABEL_STYLE, Weight = 0.3}),
            ui:LineEdit({ID = "templateInput", Text = "showID_episode_scene_", Weight = 0.7, StyleSheet = LINEEDIT_STYLE})
        }),
        ui:HGroup({Spacing = 10}, {
            ui:Label({Text = "Color:", StyleSheet = STATUS_LABEL_STYLE, Weight = 0.3}),
            ui:ComboBox({ID = "colorCombo", StyleSheet = COMBOBOX_STYLE, Weight = 0.7})
        }),
        ui:HGroup({Spacing = 10}, {
            ui:Label({Text = "Mode:", StyleSheet = STATUS_LABEL_STYLE, Weight = 0.3}),
            ui:ComboBox({ID = "modeCombo", StyleSheet = COMBOBOX_STYLE, Weight = 0.7})
        }),
        ui:HGroup({Spacing = 10}, {
            ui:Label({Text = "Marker Note:", StyleSheet = STATUS_LABEL_STYLE, Weight = 0.3}),
            ui:LineEdit({ID = "markerNote", Text = "", Weight = 0.7, PlaceholderText = "Add marker note", StyleSheet = LINEEDIT_STYLE})
        }),
        ui:VGap(10),
        ui:Button({ID = addMarkerID, Text = "Add Marker", StyleSheet = PRIMARY_ACTION_BUTTON_STYLE}),
        ui:Label({ID = statusID, Text = "Ready", StyleSheet = STATUS_LABEL_STYLE})
    }
)

local win = disp:AddWindow({
    ID = winID,
    WindowTitle = "VFX Marker Tool",
    FixedSize = {370, 300},
    BackgroundColor = {0.12, 0.12, 0.12}
}, layout)

local winItems = win:GetItems()
for _, c in ipairs(AVAILABLE_MARKER_COLORS) do
    winItems.colorCombo:AddItem(c)
end
winItems.colorCombo.CurrentText = "Blue"
for _, m in ipairs(NUMERATION_MODES) do
    winItems.modeCombo:AddItem(m)
end
winItems.modeCombo.CurrentText = "Sequential"

local function get_existing_numbers()
    if not timeline then return {} end
    local markers = timeline:GetMarkers()
    local numbers = {}
    local template = winItems.templateInput.Text or ""
    for frame, marker in pairs(markers) do
        local name = marker.name or ""
        if name:sub(1, #template) == template then
            local numStr = name:sub(#template + 1)
            local num = tonumber(numStr)
            if num then
                table.insert(numbers, num)
            end
        end
    end
    table.sort(numbers)
    return numbers
end

local function get_next_sequential_number(existing_numbers)
    if not existing_numbers or #existing_numbers == 0 then return 10 end
    return existing_numbers[#existing_numbers] + 10
end

local function get_intermediate_number(frame, existing_markers)
    local frames = {}
    for f, _ in pairs(existing_markers) do
        table.insert(frames, f)
    end
    table.sort(frames)
    local prev_frame, next_frame = nil, nil
    for i, marker_frame in ipairs(frames) do
        if marker_frame > frame then
            next_frame = marker_frame
            prev_frame = (i > 1) and frames[i - 1] or nil
            break
        end
    end
    if not next_frame then
        prev_frame = (#frames > 0) and frames[#frames] or nil
    end
    local template = winItems.templateInput.Text or ""
    local prev_number = 10
    local next_number = prev_number + 10
    if prev_frame and existing_markers[prev_frame] then
        local name = existing_markers[prev_frame].name or ""
        prev_number = tonumber(name:sub(#template + 1)) or 10
    end
    if next_frame and existing_markers[next_frame] then
        local name = existing_markers[next_frame].name or ""
        next_number = tonumber(name:sub(#template + 1)) or (prev_number + 10)
    end
    if next_number - prev_number > 5 then
        return prev_number + 5
    elseif next_number - prev_number > 1 then
        return prev_number + 1
    else
        return nil
    end
end

local function renumber_all(frame, note)
    if not timeline then return nil end
    local markers = timeline:GetMarkers()
    local template = winItems.templateInput.Text or ""
    local color = winItems.colorCombo.CurrentText or "Blue"
    local marker_list = {}
    for f, m in pairs(markers) do
        local name = m.name or ""
        if name:sub(1, #template) == template then
            table.insert(marker_list, {frame = f, name = name, note = m.note or ""})
        end
    end
    table.insert(marker_list, {frame = frame, name = template .. "TEMP", note = note or ""})
    table.sort(marker_list, function(a, b) return a.frame < b.frame end)
    for old_frame, _ in pairs(markers) do
        timeline:DeleteMarkerAtFrame(old_frame)
    end
    local new_marker_name = nil
    for i, entry in ipairs(marker_list) do
        local number = (i) * 10
        local new_name = template .. string.format("%04d", number)
        if entry.name == template .. "TEMP" then
            new_marker_name = new_name
        end
        timeline:AddMarker(entry.frame, color, new_name, entry.note or "", 1)
    end
    return new_marker_name
end

local function add_vfx_marker(ev)
    if not timeline then
        winItems[statusID].Text = "Error: No timeline open"
        return
    end
    local template = winItems.templateInput.Text or ""
    local color = winItems.colorCombo.CurrentText or "Blue"
    local mode = winItems.modeCombo.CurrentText or "Sequential"
    local note = winItems.markerNote.Text or ""
    local status_label = winItems[statusID]

    local current_timecode = timeline:GetCurrentTimecode()
    local fps_str = timeline:GetSetting("timelineFrameRate")
    if not fps_str or fps_str == "" then
        fps_str = project:GetSetting("timelineFrameRate")
    end
    local frame_rate = parse_fps(fps_str)
    local is_drop_frame = (timeline:GetSetting("timecodeDropFrame") == "DropFrame")

    local current_frame = smpte_getframes(current_timecode, frame_rate, is_drop_frame)
    local start_timecode = timeline:GetStartTimecode() or "00:00:00:00"
    local start_frames = smpte_getframes(start_timecode, frame_rate, is_drop_frame)
    local adjusted_frame = current_frame - start_frames

    local markers = timeline:GetMarkers()
    if markers[adjusted_frame] and mode ~= "Renumber All" then
        status_label.Text = "Marker already exists at frame " .. tostring(math.floor(adjusted_frame))
        return
    end

    local existing_numbers = get_existing_numbers()
    local name = nil

    if mode == "Sequential" then
        local number = get_next_sequential_number(existing_numbers)
        name = template .. string.format("%04d", number)
        timeline:AddMarker(adjusted_frame, color, name, note, 1)
    elseif mode == "Intermediate" then
        local number = get_intermediate_number(adjusted_frame, markers)
        if number == nil then
            status_label.Text = "Conflict in Intermediate mode. Manual input needed."
            return
        end
        name = template .. string.format("%04d", number)
        timeline:AddMarker(adjusted_frame, color, name, note, 1)
    elseif mode == "Renumber All" then
        name = renumber_all(adjusted_frame, note)
        if name == nil then
            status_label.Text = "Error: Could not determine new marker name"
            return
        end
    else
        status_label.Text = "Unknown mode"
        return
    end

    local timecode_str = smpte_gettc(adjusted_frame + start_frames, frame_rate, is_drop_frame)
    local relative_frame = (adjusted_frame > 0) and adjusted_frame or 0
    status_label.Text = string.format("Added %s at frame %d (%s)", name, math.floor(relative_frame), timecode_str)
end

local function on_mode_changed(ev)
    local mode = winItems.modeCombo.CurrentText or ""
    local status_label = winItems[statusID]
    if mode == "Renumber All" then
        status_label.Text = "WARNING: Renumber All Markers!"
        status_label.StyleSheet = "QLabel { color: " .. WARNING_COLOR .. "; font-size: 11px; font-weight: bold; padding: 5px 0; }"
    else
        status_label.Text = "Ready"
        status_label.StyleSheet = STATUS_LABEL_STYLE
    end
end

win.On["modeCombo"].CurrentIndexChanged = on_mode_changed
win.On[addMarkerID].Clicked = add_vfx_marker
win.On[winID].Close = function(ev) disp:ExitLoop() end

win:Show()
disp:RunLoop()
