# -*- coding: utf-8 -*-
__title__   = "Automate Views on Sheets"
__doc__     = """Automates the creation of sheets for ANY selected views.
Modes:
1. Batch Mode: Creates one sheet per selected view.
2. Matrix Mode: Places ALL selected views on a SINGLE sheet.
3. Group Mode: Creates one sheet per View Type.

Features:
- **Visual Layout Editor:** Drag, drop, and resize views on a virtual sheet.
- Smart Grid calculations.
- Auto-scales views to fit.
- Auto-Create Views capabilities.
"""

# ⬇️ IMPORTS
import clr
import System
import re
import math
from System.Collections.Generic import List
from collections import defaultdict

# Revit API
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import TaskDialog

# PyRevit GUI
from pyrevit import forms
from pyrevit import revit, script

# WPF Imports
import System.Windows
from System.Windows.Controls import Canvas, Border, TextBlock, Button, Orientation
from System.Windows.Media import Brushes, SolidColorBrush, Colors
from System.Windows import Thickness, TextAlignment, HorizontalAlignment, VerticalAlignment
from System.Windows.Input import MouseButtonState

# 📦 VARIABLES
doc = __revit__.ActiveUIDocument.Document
uidoc = __revit__.ActiveUIDocument
logger = script.get_logger()

# 🎨 XAML UI DEFINITION
xaml_content = """
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Automate Views on Sheets" Height="850" Width="1200" ResizeMode="NoResize" WindowStartupLocation="CenterScreen">
    <Window.Resources>
        <Style TargetType="TextBlock">
            <Setter Property="Foreground" Value="#333333"/>
            <Setter Property="FontFamily" Value="Segoe UI"/>
        </Style>
        <Style TargetType="GroupBox">
            <Setter Property="Margin" Value="0,5,0,5"/>
            <Setter Property="Padding" Value="10"/>
            <Setter Property="BorderBrush" Value="#CCCCCC"/>
        </Style>
        <Style TargetType="RadioButton">
            <Setter Property="Margin" Value="0,5,15,5"/>
        </Style>
        <Style TargetType="TextBox">
            <Setter Property="Height" Value="25"/>
            <Setter Property="VerticalContentAlignment" Value="Center"/>
            <Setter Property="Padding" Value="5,0,0,0"/>
        </Style>
        <Style TargetType="ComboBox">
            <Setter Property="Height" Value="25"/>
            <Setter Property="Margin" Value="0,0,0,10"/>
        </Style>
        <Style TargetType="TabItem">
            <Setter Property="FontSize" Value="14"/>
            <Setter Property="Padding" Value="10,5"/>
        </Style>
    </Window.Resources>
    
    <ScrollViewer VerticalScrollBarVisibility="Auto">
        <Grid Margin="15">
            <Grid.RowDefinitions>
                <RowDefinition Height="Auto"/>
                <RowDefinition Height="*"/>
            </Grid.RowDefinitions>

            <!-- Header -->
            <TextBlock Grid.Row="0" Text="Advanced Sheet &amp; View Creator" FontSize="22" FontWeight="Bold" Margin="0,0,0,10"/>

            <!-- Main Tabs -->
            <TabControl Grid.Row="1" Name="mainTabControl">
                
                <!-- TAB 1: CONFIGURATION -->
                <TabItem Header="1. Configure &amp; Select">
                    <Grid>
                        <Grid.RowDefinitions>
                            <RowDefinition Height="Auto"/>
                            <RowDefinition Height="Auto"/>
                            <RowDefinition Height="Auto"/>
                        </Grid.RowDefinitions>

                        <!-- Settings Section -->
                        <StackPanel Grid.Row="0">
                            <Grid>
                                <Grid.ColumnDefinitions>
                                    <ColumnDefinition Width="*"/>
                                    <ColumnDefinition Width="*"/>
                                </Grid.ColumnDefinitions>
                                
                                <!-- Left: Configuration -->
                                <StackPanel Grid.Column="0" Margin="0,0,5,0">
                                    <GroupBox Header="1. Sheet Config">
                                        <StackPanel>
                                            <TextBlock Text="Title Block:" FontWeight="SemiBold" Margin="0,0,0,5"/>
                                            <ComboBox Name="cbTitleBlocks" DisplayMemberPath="Name"/>

                                            <TextBlock Text="Viewport Type:" FontWeight="SemiBold" Margin="0,0,0,5"/>
                                            <ComboBox Name="cbViewportTypes" DisplayMemberPath="Name"/>
                                            
                                            <Grid>
                                                <Grid.ColumnDefinitions>
                                                    <ColumnDefinition Width="*"/>
                                                    <ColumnDefinition Width="*"/>
                                                </Grid.ColumnDefinitions>
                                                <StackPanel Grid.Column="0" Margin="0,0,5,0">
                                                    <TextBlock Text="Prefix:" Margin="0,0,0,2"/>
                                                    <TextBox Name="tbPrefix" Text="A-"/>
                                                </StackPanel>
                                                <StackPanel Grid.Column="1" Margin="5,0,0,0">
                                                    <TextBlock Text="Start #:" Margin="0,0,0,2"/>
                                                    <TextBox Name="tbStartNum" Text="101"/>
                                                </StackPanel>
                                            </Grid>
                                        </StackPanel>
                                    </GroupBox>
                                </StackPanel>
                                
                                <!-- Right: Modes -->
                                <StackPanel Grid.Column="1" Margin="5,0,0,0">
                                    <GroupBox Header="2. Creation Mode">
                                        <StackPanel>
                                            <RadioButton Name="rbOnePerSheet" Content="Batch (1 View per Sheet)" IsChecked="True" Checked="mode_changed"/>
                                            <RadioButton Name="rbAllOnOne" Content="Matrix (All Views on 1 Sheet)" Checked="mode_changed"/>
                                            <RadioButton Name="rbByType" Content="Grouped (1 Sheet per View Type)" Checked="mode_changed"/>
                                            
                                            <StackPanel Name="pnlSingleSheetName" Margin="0,5,0,0" IsEnabled="False" Opacity="0.5">
                                                <TextBlock Text="Sheet Name Template:" Margin="0,0,0,2"/>
                                                <TextBox Name="tbSingleSheetName" Text="General Arrangement"/>
                                            </StackPanel>
                                        </StackPanel>
                                    </GroupBox>
                                    <GroupBox Header="3. Metadata">
                                        <Grid>
                                            <Grid.ColumnDefinitions>
                                                <ColumnDefinition Width="*"/>
                                                <ColumnDefinition Width="*"/>
                                            </Grid.ColumnDefinitions>
                                            <StackPanel Grid.Column="0" Margin="0,0,5,0">
                                                <TextBlock Text="Drawn By:" Margin="0,0,0,2"/>
                                                <TextBox Name="tbDrawnBy"/>
                                            </StackPanel>
                                            <StackPanel Grid.Column="1" Margin="5,0,0,0">
                                                <TextBlock Text="Checked By:" Margin="0,0,0,2"/>
                                                <TextBox Name="tbCheckedBy"/>
                                            </StackPanel>
                                        </Grid>
                                    </GroupBox>
                                </StackPanel>
                            </Grid>
                        </StackPanel>

                        <!-- Views Section -->
                        <GroupBox Header="4. View Selection" Grid.Row="1">
                            <Grid>
                                <Grid.RowDefinitions>
                                    <RowDefinition Height="Auto"/>
                                    <RowDefinition Height="Auto"/>
                                    <RowDefinition Height="*"/>
                                </Grid.RowDefinitions>
                                
                                <Grid Grid.Row="0" Margin="0,0,0,5">
                                    <Grid.ColumnDefinitions>
                                        <ColumnDefinition Width="Auto"/>
                                        <ColumnDefinition Width="*"/>
                                    </Grid.ColumnDefinitions>
                                    <TextBlock Text="Search Views:" VerticalAlignment="Center" Margin="0,0,10,0" FontStyle="Italic"/>
                                    <TextBox Name="tbSearch" Grid.Column="1" TextChanged="search_changed"/>
                                </Grid>
                                
                                <StackPanel Grid.Row="1" Orientation="Horizontal" HorizontalAlignment="Right" Margin="0,0,0,5">
                                    <Button Content="Select All" Width="70" Height="22" Click="select_all_click" Margin="0,0,5,0"/>
                                    <Button Content="Select None" Width="70" Height="22" Click="select_none_click"/>
                                </StackPanel>

                                <ListView Name="lvViews" Grid.Row="2" SelectionMode="Extended" Height="300">
                                    <ListView.View>
                                        <GridView>
                                            <GridViewColumn Header="View Name" Width="350" DisplayMemberBinding="{Binding Name}"/>
                                            <GridViewColumn Header="Type" Width="150" DisplayMemberBinding="{Binding ViewType}"/>
                                            <GridViewColumn Header="Id" Width="80" DisplayMemberBinding="{Binding Id}"/>
                                        </GridView>
                                    </ListView.View>
                                </ListView>
                            </Grid>
                        </GroupBox>

                        <!-- Action Section -->
                        <Grid Grid.Row="2" Margin="0,10,0,0">
                            <Grid.ColumnDefinitions>
                                <ColumnDefinition Width="*"/>
                                <ColumnDefinition Width="*"/>
                            </Grid.ColumnDefinitions>
                            <Button Name="btnCancel" Content="Cancel" Grid.Column="0" Height="40" Margin="0,0,5,0" Click="cancel_click"/>
                            <Button Name="btnPreview" Content="Open Visual Layout Editor ->" Grid.Column="1" Height="40" Margin="5,0,0,0" Click="preview_click" Background="#007ACC" Foreground="White" FontWeight="Bold" FontSize="14"/>
                        </Grid>
                    </Grid>
                </TabItem>

                <!-- TAB 2: VISUAL LAYOUT EDITOR -->
                <TabItem Header="2. Visual Layout Editor" Name="tabLayout">
                    <Grid Margin="5">
                        <Grid.ColumnDefinitions>
                            <ColumnDefinition Width="220"/>
                            <ColumnDefinition Width="*"/>
                        </Grid.ColumnDefinitions>

                        <!-- Sidebar Tools -->
                        <StackPanel Grid.Column="0" Margin="0,0,10,0">
                            <TextBlock Text="Editor Tools" FontSize="16" FontWeight="Bold" Margin="0,0,0,15"/>
                            
                            <GroupBox Header="Selected View">
                                <StackPanel>
                                    <TextBlock Name="tbSelectedViewName" Text="None" FontWeight="Bold" TextWrapping="Wrap" Margin="0,0,0,10"/>
                                    <TextBlock Text="Size Scale:" Margin="0,5,0,2"/>
                                    <Slider Name="slScale" Minimum="0.2" Maximum="2.0" Value="1.0" TickFrequency="0.1" IsSnapToTickEnabled="True" ValueChanged="scale_changed" IsEnabled="False"/>
                                    <TextBlock Name="tbScaleVal" Text="1.0x" HorizontalAlignment="Right" FontSize="10"/>
                                </StackPanel>
                            </GroupBox>

                            <Button Content="Auto-Arrange (Grid)" Height="30" Margin="0,15,0,5" Click="auto_arrange_click"/>
                            <TextBlock Text="*Drag boxes to move" FontSize="10" Foreground="Gray" HorizontalAlignment="Center" Margin="0,0,0,20"/>
                            
                            <Button Content="Generate Sheets" Height="50" Background="#28a745" Foreground="White" FontWeight="Bold" FontSize="16" Click="generate_visual_click"/>
                            <Button Content="&lt;- Back to Config" Height="30" Margin="0,10,0,0" Click="back_to_config_click"/>
                        </StackPanel>

                        <!-- Canvas Area -->
                        <Border Grid.Column="1" BorderBrush="#333" BorderThickness="2" Background="#F0F0F0">
                            <!-- Viewbox ensures the canvas scales to fit the window while keeping aspect ratio -->
                            <Viewbox Stretch="Uniform" Margin="20">
                                <!-- White sheet background with drop shadow effect -->
                                <Grid Width="840" Height="594"> <!-- A1 Aspect Ratio Base -->
                                    <Border Background="White" Effect="{DynamicResource {x:Static SystemParameters.DropShadow}}"/>
                                    <Canvas Name="sheetCanvas" Background="Transparent" MouseLeftButtonDown="canvas_mouse_down" MouseLeftButtonUp="canvas_mouse_up" MouseMove="canvas_mouse_move"/>
                                    <!-- Title Block Placeholder -->
                                    <Border BorderBrush="Gray" BorderThickness="1" Width="800" Height="554" VerticalAlignment="Center" HorizontalAlignment="Center" IsHitTestVisible="False">
                                        <TextBlock Text="Title Block Area" Foreground="LightGray" VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="10"/>
                                    </Border>
                                </Grid>
                            </Viewbox>
                        </Border>
                    </Grid>
                </TabItem>

                <!-- TAB 3: AUTO-CREATE VIEWS -->
                <TabItem Header="3. Auto-Create Views">
                    <Grid Margin="5">
                        <Grid.RowDefinitions>
                            <RowDefinition Height="Auto"/>
                            <RowDefinition Height="*"/>
                            <RowDefinition Height="Auto"/>
                        </Grid.RowDefinitions>

                        <TextBlock Grid.Row="0" Text="Generate new views if missing:" FontSize="14" FontWeight="Bold" Margin="0,0,0,10"/>

                        <StackPanel Grid.Row="1">
                            <GroupBox Header="Option A: Create Plan Views from Levels">
                                <StackPanel>
                                    <TextBlock Text="Select View Types (Multi-select allowed):" Margin="0,0,0,5"/>
                                    <ListBox Name="lbPlanTypes" Height="80" SelectionMode="Extended" DisplayMemberPath="Name" Margin="0,0,0,10"/>
                                    <TextBlock Text="Select Levels:" Margin="0,0,0,5"/>
                                    <ListBox Name="lbLevels" Height="100" SelectionMode="Extended" DisplayMemberPath="Name" Margin="0,0,0,10"/>
                                    <Button Content="Create Plans" Height="30" Click="create_plans_click" Background="#DDDDDD"/>
                                </StackPanel>
                            </GroupBox>

                            <GroupBox Header="Option B: Duplicate Existing View(s)" Margin="0,10,0,0">
                                <StackPanel>
                                    <TextBlock Text="Select Views (to clone) in Tab 1 list FIRST, then:" Margin="0,0,0,5"/>
                                    <StackPanel Orientation="Horizontal" Margin="0,0,0,10">
                                        <TextBlock Text="Suffix:" VerticalAlignment="Center" Margin="0,0,5,0"/>
                                        <TextBox Name="tbDupSuffix" Text=" - Copy" Width="150"/>
                                    </StackPanel>
                                    <Button Content="Duplicate Selected Views" Height="30" Click="duplicate_view_click" Background="#DDDDDD"/>
                                </StackPanel>
                            </GroupBox>
                            
                            <GroupBox Header="Option C: Auto-Generate Sections" Margin="0,10,0,0">
                                <StackPanel>
                                    <TextBlock Text="Generates 4 sections (N/S/E/W) around project center." Margin="0,0,0,5"/>
                                    <StackPanel Orientation="Horizontal" Margin="0,0,0,10">
                                        <CheckBox Name="chkSecNorth" Content="North" IsChecked="True" Margin="0,0,10,0"/>
                                        <CheckBox Name="chkSecSouth" Content="South" IsChecked="True" Margin="0,0,10,0"/>
                                        <CheckBox Name="chkSecEast" Content="East" IsChecked="True" Margin="0,0,10,0"/>
                                        <CheckBox Name="chkSecWest" Content="West" IsChecked="True"/>
                                    </StackPanel>
                                    <Button Content="Generate Sections" Height="30" Click="create_sections_click" Background="#DDDDDD"/>
                                </StackPanel>
                            </GroupBox>
                        </StackPanel>
                    </Grid>
                </TabItem>
            </TabControl>
        </Grid>
    </ScrollViewer>
</Window>
"""

# 🧠 DATA CLASS FOR UI ITEMS
class ElementItem:
    def __init__(self, element, name_override=None):
        self.Element = element
        self.Id = element.Id
        if name_override: self.Name = name_override
        else:
            try: self.Name = element.Name
            except:
                try: 
                    p = element.get_Parameter(BuiltInParameter.SYMBOL_NAME_PARAM)
                    self.Name = p.AsString() if p else "Unnamed"
                except: self.Name = "Element {}".format(element.Id)
        if hasattr(element, 'ViewType'): self.ViewType = str(element.ViewType)

# 🖥️ MAIN UI CLASS
class MainWindow(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, xaml_content, literal_string=True)
        
        # --- TAB 1 INIT ---
        self.cbTitleBlocks.ItemsSource = self.get_title_blocks()
        if self.cbTitleBlocks.Items.Count > 0: self.cbTitleBlocks.SelectedIndex = 0
        self.cbViewportTypes.ItemsSource = self.get_viewport_types()
        if self.cbViewportTypes.Items.Count > 0: self.cbViewportTypes.SelectedIndex = 0
        self.refresh_view_list()

        # --- TAB 2 INIT ---
        self.lbLevels.ItemsSource = self.get_levels()
        self.lbPlanTypes.ItemsSource = self.get_plan_types()
        if self.lbPlanTypes.Items.Count > 0: self.lbPlanTypes.SelectAll()
        
        # --- VISUAL EDITOR STATE ---
        self.drag_start_point = None
        self.dragged_element = None
        self.selected_element = None
        self.canvas_scale_map = {} # Map UI Element -> Scale Factor (float)
        self.element_view_map = {} # Map UI Element -> ViewItem

    # --- DATA FETCHERS ---
    def get_title_blocks(self):
        tbs = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks).OfClass(FamilySymbol).ToElements()
        items = []
        for tb in tbs:
            try:
                fam_name = tb.FamilyName
                type_name = tb.Name
                name = "{} - {}".format(fam_name, type_name)
            except:
                try:
                    p_fam = tb.get_Parameter(BuiltInParameter.ALL_MODEL_FAMILY_NAME)
                    p_type = tb.get_Parameter(BuiltInParameter.SYMBOL_NAME_PARAM)
                    f_name = p_fam.AsString() if p_fam else "Unknown Family"
                    t_name = p_type.AsString() if p_type else "Unknown Type"
                    name = "{} - {}".format(f_name, t_name)
                except:
                    name = "TitleBlock {}".format(tb.Id)
            items.append(ElementItem(tb, name))
        return sorted(items, key=lambda x: x.Name)

    def get_viewport_types(self):
        vps = FilteredElementCollector(doc).OfClass(ElementType).OfCategory(BuiltInCategory.OST_Viewports).ToElements()
        return sorted([ElementItem(vp) for vp in vps], key=lambda x: x.Name)

    def get_levels(self):
        levels = FilteredElementCollector(doc).OfClass(Level).ToElements()
        return sorted([ElementItem(l) for l in levels], key=lambda x: x.Element.Elevation)

    def get_plan_types(self):
        types = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
        valid = []
        for t in types:
            if t.ViewFamily == ViewFamily.FloorPlan or t.ViewFamily == ViewFamily.CeilingPlan:
                try: t_name = t.Name
                except: t_name = "Type " + str(t.Id)
                valid.append(ElementItem(t, "{} ({})".format(t_name, str(t.ViewFamily))))
        return sorted(valid, key=lambda x: x.Name)

    def refresh_view_list(self):
        self.all_view_items = self.get_available_views()
        self.lvViews.ItemsSource = self.all_view_items

    def get_available_views(self):
        relevant_types = ["FloorPlan", "CeilingPlan", "Elevation", "Section", "ThreeD", "DraftingView", "AreaPlan", "EngineeringPlan"]
        all_views = FilteredElementCollector(doc).OfClass(View).WhereElementIsNotElementType().ToElements()
        valid_views = []
        for v in all_views:
            if v.IsTemplate: continue
            is_placed = False
            try:
                if v.SheetId.IntegerValue > -1: is_placed = True
            except: pass
            if not is_placed:
                try:
                    p = v.get_Parameter(BuiltInParameter.VIEW_SHEET_NUMBER)
                    if p and p.AsString() and p.AsString().strip(): is_placed = True
                except: pass
            if is_placed: continue
            try:
                if str(v.ViewType) in relevant_types:
                    valid_views.append(ElementItem(v))
            except: pass
        return sorted(valid_views, key=lambda x: x.Name)

    # --- HELPERS ---
    def sheet_exists(self, number):
        collector = FilteredElementCollector(doc).OfClass(ViewSheet)
        for sheet in collector:
            if sheet.SheetNumber == number: return True
        return False

    def sanitize_name(self, name):
        clean_name = re.sub(r'[\\:\{\}\[\]\|;<>?`~]+', '', name)
        return clean_name if clean_name else "Unnamed"

    def auto_crop(self, view):
        try:
            view.CropBoxActive = True
            view.CropBoxVisible = False
        except: pass

    # EVENTS
    def search_changed(self, sender, e):
        text = self.tbSearch.Text.lower()
        if not text: self.lvViews.ItemsSource = self.all_view_items
        else: self.lvViews.ItemsSource = [v for v in self.all_view_items if text in v.Name.lower()]

    def mode_changed(self, sender, e):
        is_batch = self.rbOnePerSheet.IsChecked
        self.pnlSingleSheetName.IsEnabled = not is_batch
        self.pnlSingleSheetName.Opacity = 0.5 if is_batch else 1.0

    def select_all_click(self, sender, e): self.lvViews.SelectAll()
    def select_none_click(self, sender, e): self.lvViews.UnselectAll()
    def cancel_click(self, sender, e): self.Close()
    def back_to_config_click(self, sender, e): self.mainTabControl.SelectedIndex = 0

    # --- CREATION LOGIC ---
    def create_plans_click(self, sender, e):
        sel_types = list(self.lbPlanTypes.SelectedItems)
        sel_levels = list(self.lbLevels.SelectedItems)
        if not sel_types or not sel_levels: return forms.alert("Select Types and Levels.")
        
        t = Transaction(doc, "Create Plans")
        t.Start()
        try:
            for l in sel_levels:
                for ty in sel_types:
                    v = ViewPlan.Create(doc, ty.Id, l.Id)
                    self.auto_crop(v)
            t.Commit()
            forms.alert("Created plans.")
            self.refresh_view_list()
        except Exception as ex:
            t.RollBack()
            forms.alert(str(ex))

    def duplicate_view_click(self, sender, e):
        sel = list(self.lvViews.SelectedItems)
        suf = self.tbDupSuffix.Text
        if not sel: return forms.alert("Select views in Tab 1.")
        
        t = Transaction(doc, "Duplicate")
        t.Start()
        try:
            for v_item in sel:
                nid = v_item.Element.Duplicate(ViewDuplicateOption.WithDetailing)
                doc.GetElement(nid).Name = v_item.Name + suf
            t.Commit()
            forms.alert("Views duplicated.")
            self.refresh_view_list()
        except:
            t.RollBack()

    def create_sections_click(self, sender, e):
        vft = FilteredElementCollector(doc).OfClass(ViewFamilyType).ToElements()
        sec_type = next((v for v in vft if v.ViewFamily == ViewFamily.Section), None)
        if not sec_type: return
        walls = FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_Walls).WhereElementIsNotElementType().ToElements()
        if not walls: return forms.alert("No walls.")
        
        min_pt = XYZ(99999, 99999, 0)
        max_pt = XYZ(-99999, -99999, 0)
        for w in walls:
            bb = w.get_BoundingBox(None)
            if bb:
                if bb.Min.X < min_pt.X: min_pt = XYZ(bb.Min.X, min_pt.Y, min_pt.Z)
                if bb.Min.Y < min_pt.Y: min_pt = XYZ(min_pt.X, bb.Min.Y, min_pt.Z)
                if bb.Max.X > max_pt.X: max_pt = XYZ(bb.Max.X, max_pt.Y, max_pt.Z)
                if bb.Max.Y > max_pt.Y: max_pt = XYZ(max_pt.X, bb.Max.Y, max_pt.Z)
        center = (min_pt + max_pt)/2
        width = max_pt.X - min_pt.X
        depth = max_pt.Y - min_pt.Y
        t = Transaction(doc, "Sections")
        t.Start()
        try:
            def mk_sec(n, o, vd, ud, w, h):
                bb = BoundingBoxXYZ()
                bb.Transform = Transform.Identity
                bb.Transform.Origin = o
                bb.Transform.BasisX = vd.CrossProduct(ud)
                bb.Transform.BasisY = ud
                bb.Transform.BasisZ = vd
                bb.Min = XYZ(-w/2, -h/2, -10)
                bb.Max = XYZ(w/2, h/2, 100)
                s = ViewSection.CreateSection(doc, sec_type.Id, bb)
                try: s.Name = "Auto " + n
                except: pass
            z = (min_pt.Z+max_pt.Z)/2
            if self.chkSecSouth.IsChecked: mk_sec("South", XYZ(center.X, min_pt.Y-15, z), XYZ(0,1,0), XYZ(0,0,1), width*1.5, 50)
            if self.chkSecNorth.IsChecked: mk_sec("North", XYZ(center.X, max_pt.Y+15, z), XYZ(0,-1,0), XYZ(0,0,1), width*1.5, 50)
            if self.chkSecEast.IsChecked: mk_sec("East", XYZ(max_pt.X+15, center.Y, z), XYZ(-1,0,0), XYZ(0,0,1), depth*1.5, 50)
            if self.chkSecWest.IsChecked: mk_sec("West", XYZ(min_pt.X-15, center.Y, z), XYZ(1,0,0), XYZ(0,0,1), depth*1.5, 50)
            t.Commit()
            self.refresh_view_list()
            forms.alert("Sections created.")
        except: t.RollBack()

    # --- VISUAL EDITOR LOGIC ---
    def preview_click(self, sender, e):
        sel_views = list(self.lvViews.SelectedItems)
        if not sel_views: return forms.alert("Select views first.")
        
        # Reset Visual Editor
        self.sheetCanvas.Children.Clear()
        self.canvas_scale_map = {}
        self.element_view_map = {}
        self.selected_element = None
        self.slScale.IsEnabled = False
        
        # Initial Auto-Arrange (Grid) - Using Fixed Virtual Dimensions to avoid NaN
        count = len(sel_views)
        rows = int(math.ceil(math.sqrt(count)))
        cols = int(math.ceil(count/float(rows)))
        
        c_width = 840.0
        c_height = 594.0
        cell_w = c_width / cols
        cell_h = c_height / rows
        
        # Create Visual Blocks
        for i, v_item in enumerate(sel_views):
            # Border (Box)
            b = Border()
            b.Width = cell_w * 0.8 # Padding
            b.Height = cell_h * 0.8
            b.Background = SolidColorBrush(Colors.LightBlue)
            b.BorderBrush = Brushes.SteelBlue
            b.BorderThickness = Thickness(1)
            b.CornerRadius = System.Windows.CornerRadius(5)
            b.ToolTip = v_item.Name
            
            # Text inside
            tb = TextBlock()
            tb.Text = v_item.Name
            tb.TextWrapping = System.Windows.TextWrapping.Wrap
            tb.VerticalAlignment = VerticalAlignment.Center
            tb.HorizontalAlignment = HorizontalAlignment.Center
            tb.TextAlignment = TextAlignment.Center
            b.Child = tb
            
            # Position
            r = i // cols
            c = i % cols
            left = (c * cell_w) + (cell_w - b.Width)/2
            top = (r * cell_h) + (cell_h - b.Height)/2
            
            Canvas.SetLeft(b, left)
            Canvas.SetTop(b, top)
            
            # Register
            self.sheetCanvas.Children.Add(b)
            self.element_view_map[b] = v_item
            self.canvas_scale_map[b] = 1.0 # Default scale multiplier
            
        self.mainTabControl.SelectedIndex = 1

    def auto_arrange_click(self, sender, e):
        # Re-run grid layout on existing children
        children = [c for c in self.sheetCanvas.Children]
        count = len(children)
        if count == 0: return
        
        rows = int(math.ceil(math.sqrt(count)))
        cols = int(math.ceil(count/float(rows)))
        
        c_width = 840.0
        c_height = 594.0
        cell_w = c_width / cols
        cell_h = c_height / rows
        
        for i, b in enumerate(children):
            # Reset Size base
            b.Width = cell_w * 0.8 
            b.Height = cell_h * 0.8
            
            r = i // cols
            c = i % cols
            left = (c * cell_w) + (cell_w - b.Width)/2
            top = (r * cell_h) + (cell_h - b.Height)/2
            Canvas.SetLeft(b, left)
            Canvas.SetTop(b, top)
            
            # Reset scale map
            self.canvas_scale_map[b] = 1.0

    def canvas_mouse_down(self, sender, e):
        if e.Source == self.sheetCanvas: 
            # Clicked on empty space -> Deselect
            if self.selected_element:
                self.selected_element.BorderBrush = Brushes.SteelBlue
                self.selected_element.BorderThickness = Thickness(1)
                self.selected_element = None
                self.slScale.IsEnabled = False
                self.tbSelectedViewName.Text = "None"
            return

        # Clicked on Element
        clicked_el = e.Source
        # Walk up tree to find the Border we added
        while clicked_el and not isinstance(clicked_el, Border):
            clicked_el = System.Windows.Media.VisualTreeHelper.GetParent(clicked_el)
        
        if clicked_el and clicked_el in self.element_view_map:
            # Handle Selection Visuals
            if self.selected_element:
                self.selected_element.BorderBrush = Brushes.SteelBlue
                self.selected_element.BorderThickness = Thickness(1)
            
            self.selected_element = clicked_el
            self.selected_element.BorderBrush = Brushes.Orange
            self.selected_element.BorderThickness = Thickness(3)
            
            # Update Sidebar
            self.tbSelectedViewName.Text = self.element_view_map[clicked_el].Name
            self.slScale.IsEnabled = True
            # Set slider without triggering event loop if possible, or just let it update
            current_scale = self.canvas_scale_map.get(clicked_el, 1.0)
            self.slScale.Value = current_scale
            self.tbScaleVal.Text = "{:.1f}x".format(current_scale)

            # Init Drag
            self.drag_start_point = e.GetPosition(self.sheetCanvas)
            self.dragged_element = clicked_el
            self.dragged_element.CaptureMouse()

    def canvas_mouse_up(self, sender, e):
        if self.dragged_element:
            self.dragged_element.ReleaseMouseCapture()
            self.dragged_element = None

    def canvas_mouse_move(self, sender, e):
        if self.dragged_element and e.LeftButton == MouseButtonState.Pressed:
            current_pos = e.GetPosition(self.sheetCanvas)
            offset_x = current_pos.X - self.drag_start_point.X
            offset_y = current_pos.Y - self.drag_start_point.Y
            
            old_left = Canvas.GetLeft(self.dragged_element)
            old_top = Canvas.GetTop(self.dragged_element)
            
            Canvas.SetLeft(self.dragged_element, old_left + offset_x)
            Canvas.SetTop(self.dragged_element, old_top + offset_y)
            
            self.drag_start_point = current_pos

    def scale_changed(self, sender, e):
        if self.selected_element:
            val = self.slScale.Value
            self.tbScaleVal.Text = "{:.1f}x".format(val)
            
            old_scale = self.canvas_scale_map.get(self.selected_element, 1.0)
            if old_scale == 0: old_scale = 1.0
            ratio = val / old_scale
            
            self.selected_element.Width = self.selected_element.Width * ratio
            self.selected_element.Height = self.selected_element.Height * ratio
            
            self.canvas_scale_map[self.selected_element] = val

    def perform_scale(self, doc, vp, sheet, target_w, target_h):
        try:
            view_id = vp.ViewId
            view_elem = doc.GetElement(view_id)
            if isinstance(view_elem, View3D) and view_elem.IsPerspective: return 
            
            doc.Regenerate()
            vp_bbox = vp.get_BoundingBox(sheet)
            if not vp_bbox: return
            
            vp_w = vp_bbox.Max.X - vp_bbox.Min.X
            vp_h = vp_bbox.Max.Y - vp_bbox.Min.Y
            if vp_w <= 0.01 or vp_h <= 0.01: return 

            safe_target_w = target_w * 0.95 # Tighter fit for visual editor
            safe_target_h = target_h * 0.95
            ratio_w = vp_w / safe_target_w
            ratio_h = vp_h / safe_target_h
            required_shrink_factor = max(ratio_w, ratio_h)
            
            current_scale_int = view_elem.Scale
            new_scale_int = int(current_scale_int * required_shrink_factor)
            if new_scale_int < 1: new_scale_int = 1
            if abs(new_scale_int - current_scale_int) > 1:
                view_elem.Scale = new_scale_int
                doc.Regenerate()
        except Exception as e:
            pass

    def generate_visual_click(self, sender, e):
        sel_tb = self.cbTitleBlocks.SelectedItem
        sel_vp_type = self.cbViewportTypes.SelectedItem
        prefix = self.tbPrefix.Text
        try: start_num = int(self.tbStartNum.Text)
        except: start_num = 101
        
        if not sel_tb: return forms.alert("Select Title Block in Tab 1.")
        
        # 1. CAPTURE DATA BEFORE CLOSING UI
        # Store elements state in a Python list (not dependent on UI thread)
        visual_data = []
        canvas_w = 840.0
        canvas_h = 594.0
        
        for element, view_item in self.element_view_map.items():
            visual_data.append({
                "view_item": view_item,
                "vis_left": Canvas.GetLeft(element),
                "vis_top": Canvas.GetTop(element),
                "vis_w": element.Width,
                "vis_h": element.Height
            })
            
        self.Close()
        
        t_group = TransactionGroup(doc, "Visual Sheet Gen")
        t_group.Start()
        
        t = None # Flag for inner transaction
        
        try:
            t = Transaction(doc, "Create Visual Sheet")
            t.Start()
            
            # Create Sheet
            new_sheet = ViewSheet.Create(doc, sel_tb.Id)
            new_sheet.SheetNumber = "{}{}".format(prefix, start_num)
            try: new_sheet.Name = self.tbSingleSheetName.Text or "Visual Layout"
            except: pass
            
            if self.tbDrawnBy.Text: new_sheet.DrawnBy = self.tbDrawnBy.Text
            if self.tbCheckedBy.Text: new_sheet.CheckedBy = self.tbCheckedBy.Text
            
            doc.Regenerate()
            
            # Get TitleBlock Geometry
            tb_inst = FilteredElementCollector(doc, new_sheet.Id).OfCategory(BuiltInCategory.OST_TitleBlocks).FirstElement()
            min_pt, max_pt = XYZ(0,0,0), XYZ(2.75, 1.9, 0) # Defaults
            if tb_inst:
                bb = tb_inst.get_BoundingBox(new_sheet)
                min_pt, max_pt = bb.Min, bb.Max
            
            tb_w = max_pt.X - min_pt.X
            tb_h = max_pt.Y - min_pt.Y
            
            # --- COORDINATE MAPPING ---
            scale_x = tb_w / canvas_w
            scale_y = tb_h / canvas_h
            
            for item in visual_data:
                view_item = item["view_item"]
                if Viewport.CanAddViewToSheet(doc, new_sheet.Id, view_item.Element.Id):
                    vis_left = item["vis_left"]
                    vis_top = item["vis_top"]
                    vis_w = item["vis_w"]
                    vis_h = item["vis_h"]
                    
                    vis_cx = vis_left + (vis_w / 2.0)
                    vis_cy = vis_top + (vis_h / 2.0)
                    
                    # Convert to Revit Coords
                    # X: MinX + (VisX * scaleX)
                    revit_x = min_pt.X + (vis_cx * scale_x)
                    # Y: MaxY - (VisY * scaleY)  <-- Flip Y from Top
                    revit_y = max_pt.Y - (vis_cy * scale_y)
                    
                    placement_pt = XYZ(revit_x, revit_y, 0)
                    
                    vp = Viewport.Create(doc, new_sheet.Id, view_item.Element.Id, placement_pt)
                    if sel_vp_type: vp.ChangeTypeId(sel_vp_type.Id)
                    
                    # Scaling
                    target_revit_w = vis_w * scale_x
                    target_revit_h = vis_h * scale_y
                    
                    self.perform_scale(doc, vp, new_sheet, target_revit_w, target_revit_h)
                    vp.SetBoxCenter(placement_pt)
            
            t.Commit()
            t_group.Assimilate()
            forms.alert("Sheet Created Successfully!")
            
        except Exception as ex:
            if t and t.GetStatus() == TransactionStatus.Started:
                t.RollBack()
            t_group.RollBack()
            forms.alert("Error generating sheet: {}".format(ex))

# 🚀 RUN THE APP
if __name__ == '__main__':
    MainWindow().ShowDialog()
