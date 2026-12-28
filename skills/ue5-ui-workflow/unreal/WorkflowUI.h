#pragma once

#include "Blueprint/WidgetTree.h"
#include "Brushes/SlateColorBrush.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CheckBox.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ScrollBox.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Styling/CoreStyle.h"

namespace WorkflowUI
{
struct FTheme
{
    FLinearColor Ink, Panel, Paper, Accent, Muted, Warm;
    int32 Display, Heading, Body, Caption, Unit;
};

// Widgets are owned by the host tree. Call from the game thread.
struct FKit
{
    UWidgetTree* Tree;
    FTheme T;

    template<class Widget> Widget* Make() const { return Tree->ConstructWidget<Widget>(); }

    UTextBlock* Label(const FText& Value, int32 Size, FLinearColor Color,
                      FName Face = TEXT("Regular"), int32 Tracking = 0) const
    {
        auto* W = Make<UTextBlock>();
        auto Font = FCoreStyle::GetDefaultFontStyle(Face, Size);
        Font.LetterSpacing = Tracking;
        W->SetFont(Font);
        W->SetText(Value);
        W->SetColorAndOpacity(Color);
        return W;
    }

    USizeBox* Box(UWidget* Child, float Width, float Height = 0) const
    {
        auto* W = Make<USizeBox>();
        if (Width > 0) W->SetWidthOverride(Width);
        if (Height > 0) W->SetHeightOverride(Height);
        W->AddChild(Child);
        return W;
    }

    UBorder* Surface(UWidget* Child, FLinearColor Fill, FMargin Padding) const
    {
        auto* W = Make<UBorder>();
        W->SetBrush(FSlateColorBrush(FLinearColor::White));
        W->SetBrushColor(Fill);
        W->SetPadding(Padding);
        W->SetContent(Child);
        return W;
    }

    void Highlight(UButton* W, bool Selected) const
    {
        FButtonStyle Style;
        Style.SetNormal(FSlateColorBrush(Selected ? T.Accent : T.Panel))
            .SetHovered(FSlateColorBrush(Selected ? T.Accent : T.Ink))
            .SetPressed(FSlateColorBrush(Selected ? T.Paper : T.Panel))
            .SetDisabled(FSlateColorBrush(T.Ink))
            .SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0,2,0,0));
        W->SetStyle(Style);
        CastChecked<UTextBlock>(W->GetContent())->SetColorAndOpacity(Selected ? T.Ink : T.Paper);
    }

    UButton* Button(const FText& Title, bool Selected = false) const
    {
        auto* W = Make<UButton>();
        auto* Slot = CastChecked<UButtonSlot>(W->AddChild(Label(Title,T.Body,T.Paper,TEXT("Bold"))));
        Slot->SetPadding(FMargin(3*T.Unit, T.Unit));
        Slot->SetHorizontalAlignment(HAlign_Left);
        Slot->SetVerticalAlignment(VAlign_Center);
        Highlight(W, Selected);
        return W;
    }

    UCheckBox* Toggle(const FText& Title, bool Checked) const
    {
        auto* W = Make<UCheckBox>();
        W->SetContent(Label(Title,T.Body,T.Paper));
        W->SetIsChecked(Checked);
        return W;
    }

    USlider* Slider(float Value, float Step = .05f) const
    {
        auto* W = Make<USlider>();
        W->SetStepSize(FMath::Clamp(Step, .001f, 1.f));
        W->SetValue(FMath::Clamp(Value,0.f,1.f));
        W->SetSliderBarColor(T.Muted);
        W->SetSliderHandleColor(T.Accent);
        return W;
    }

    UHorizontalBox* Tabs(const TArray<FText>& Titles, int32 Current, TArray<UButton*>& Out) const
    {
        auto* Row = Make<UHorizontalBox>();
        Out.Reset();
        for (int32 I=0; I<Titles.Num(); ++I)
        {
            auto* W = Button(Titles[I], I==Current);
            Row->AddChildToHorizontalBox(W)->SetPadding(FMargin(0,0,T.Unit,0));
            Out.Add(W);
        }
        return Row;
    }

    UScrollBox* List(const TArray<UWidget*>& Rows) const
    {
        auto* W = Make<UScrollBox>();
        for (auto* Row : Rows) W->AddChild(Row);
        return W;
    }

    UBorder* Modal(const FText& Heading, UWidget* Body, UWidget* Actions) const
    {
        auto* Column = Make<UVerticalBox>();
        Column->AddChildToVerticalBox(Label(Heading,T.Heading,T.Paper,TEXT("Bold")));
        Column->AddChildToVerticalBox(Body)->SetPadding(FMargin(0,3*T.Unit));
        Column->AddChildToVerticalBox(Actions);
        return Surface(Column,T.Ink,FMargin(4*T.Unit));
    }

    void Tooltip(UWidget* Owner, const FText& Help) const
    {
        Owner->SetToolTip(Surface(Label(Help,T.Caption,T.Paper),T.Ink,FMargin(2*T.Unit)));
    }
};
}
