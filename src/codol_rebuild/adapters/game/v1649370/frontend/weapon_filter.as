// 终版大厅的两处分组调用进入这里，原视图随后继续刷新网格、计数及预览。
package {
    import codo.common.CFunctionCommonContainer;
    import codo.shared.comboBox;
    import codo.utils.LocalizeUtil;
    import codo.views.LoadoutSelectionView;
    import codo.views.MarketplaceView;
    import flash.display.MovieClip;
    import flash.geom.Rectangle;

    public function setItemsData(owner:Object, firstGroup:Array, secondGroup:Array,
                                 firstGroupFirst:Boolean, withHeaders:Boolean = true,
                                 firstLabel:String = null, secondLabel:String = null):void {
        if (owner is MarketplaceView || owner is LoadoutSelectionView) {
            var controls:Object = owner.myMarketplaceControls;
            var state:Object = controls.getChildByName("baseWeaponFilter");
            // 原生 getter 直接按索引读取 Vector。初次发布或空分类时先检查入口数据。
            var sidebar:Object = owner.myFilter;
            var categories:Array = sidebar.getListData();
            var categoryIndex:int = sidebar.getSelectedIndex();
            var category:Object = categories && categoryIndex >= 0 && categoryIndex < categories.length
                ? sidebar.currentCategory : null;
            var categoryData:Object = category ? category.getData() : null;
            var slot:String = categoryData ? categoryData.id : null;
            if (slot == "primary" || slot == "secondary" || slot == "sword") {
                if (!state) state = createWeaponFilter(owner, controls);
                var anchor:Object = controls.mySecondaryFilterSelector;
                const headerWidthIncrease:Number = 40;
                state.x = anchor.x - headerWidthIncrease;
                state.y = anchor.y;
                state.selector.width = anchor.width + headerWidthIncrease;
                // 原版 draw 按箭头宽度分配标题，文字层还有左缩进。仅在标题自身坐标内裁切。
                var headerLabel:Object = state.selector.myLabel;
                headerLabel.scrollRect = new Rectangle(0, 0, state.selector.width - headerLabel.x - 4,
                                                       headerLabel.height);
                state.visible = true;
                if (!state.replaying) {
                    var subcategories:String = category.subcategoryStates.join(",");
                    if (state.category !== category || state.subcategories != subcategories) {
                        state.selectedBase = 0;
                    }
                    state.category = category;
                    state.subcategories = subcategories;
                    state.firstGroup = firstGroup;
                    state.secondGroup = secondGroup;
                    state.firstGroupFirst = firstGroupFirst;
                    rebuildWeaponOptions(state, firstGroup, secondGroup);
                }
                if (state.selectedBase > 0) {
                    firstGroup = matchingWeapons(firstGroup, state.selectedBase);
                    secondGroup = matchingWeapons(secondGroup, state.selectedBase);
                }
            } else {
                discardWeaponFilter(state);
            }
        }
        // 仓库原调用使用三个参数的默认标题，商城自行提供两个本地化标签。
        if (firstLabel === null) {
            owner.myScrollGrid.setItemsData(firstGroup, secondGroup, firstGroupFirst);
        } else {
            owner.myScrollGrid.setItemsData(firstGroup, secondGroup, firstGroupFirst,
                                            withHeaders, firstLabel, secondLabel);
        }
    }

    public function setItemsDataCustom(owner:Object, groups:Array):void {
        discardWeaponFilter(owner.myMarketplaceControls.getChildByName("baseWeaponFilter"));
        owner.myScrollGrid.setItemsDataCustom(groups);
    }

    // 控件、候选物品及回调都属于当前页面。控件复用原皮肤，事件仅在本页处理。
    internal function createWeaponFilter(owner:Object, controls:Object):Object {
        var state:Object = new MovieClip();
        state.name = "baseWeaponFilter";
        state.owner = owner;
        state.selectedBase = 0;
        state.replaying = false;
        state.updatingOptions = false;
        var selector:Object = new comboBox();
        state.selector = selector;
        selector.singleOptionMode = true;
        selector.showSelectionInHeader = true;
        // 展开菜单沿用原版的 240 宽度，给滚动条、行首缩进和带空格的型号名留位。
        // 收起时的按钮宽度由工具栏锚点单独设置。
        selector.allowScrolling = true;
        selector.myScrollList.settings.itemPadding = 2;
        state.addChild(selector);
        controls.addChild(state);
        selector.addEventListener("evt_change", onWeaponSelectionChanged);
        return state;
    }

    internal function discardWeaponFilter(state:Object):void {
        if (!state) return;
        state.selector.removeEventListener("evt_change", onWeaponSelectionChanged);
        state.parent.removeChild(state);
    }

    internal function weaponFamily(product:Object):int {
        if (!product || product.type != "wea") return 0;
        return product.baseID > 0 ? int(product.baseID) : int(product.id);
    }

    internal function matchingWeapons(group:Array, selectedBase:int):Array {
        var result:Array = [];
        for each (var product:Object in group) {
            if (weaponFamily(product) == selectedBase) result.push(product);
        }
        return result;
    }

    internal function weaponNameParts(label:String):Array {
        // 原生物品名可能是 @ 本地化键。按可见型号排序，开头的引号和口径的小数点不参与比较。
        var displayName:String = LocalizeUtil.localize(label).toLowerCase().replace(/^[\s."'“”‘’]+/, "");
        var parts:Array = displayName.split(/([0-9]+)/);
        // split 保留捕获的数字段，偶数位置总是文字，数字开头的名称首段为空。
        for (var index:int = 1; index < parts.length; index += 2) {
            parts[index] = Number(parts[index]);
        }
        return parts;
    }

    internal function compareWeaponOptions(first:Object, second:Object):int {
        var firstParts:Array = first.nameParts;
        var secondParts:Array = second.nameParts;
        var sharedLength:int = Math.min(firstParts.length, secondParts.length);
        for (var index:int = 0; index < sharedLength; index++) {
            if (firstParts[index] !== secondParts[index]) {
                return firstParts[index] < secondParts[index] ? -1 : 1;
            }
        }
        if (firstParts.length != secondParts.length) return firstParts.length - secondParts.length;
        return int(first.id) - int(second.id);
    }

    internal function rebuildWeaponOptions(state:Object, firstGroup:Array, secondGroup:Array):void {
        var options:Array = [];
        var seen:Object = {};
        var candidates:Array = firstGroup.concat(secondGroup);
        var baseProducts:Object = {};
        var product:Object;
        for each (product in candidates) {
            if (product && product.type == "wea") baseProducts[product.id] = product;
        }
        for each (product in candidates) {
            var baseId:int = weaponFamily(product);
            if (baseId <= 0 || seen[baseId]) continue;
            seen[baseId] = true;
            var base:Object = baseProducts[baseId];
            if (!base) base = CFunctionCommonContainer.GetItemInfo(baseId);
            if (!base || base.id != baseId || !base.name) continue;
            options.push({id:baseId, label:base.name, enabled:true, nameParts:weaponNameParts(base.name)});
        }
        options.sort(compareWeaponOptions);
        options.unshift({id:0, label:"全部基础款", enabled:true});
        var selectedIndex:int = 0;
        for (var index:int = 1; index < options.length; index++) {
            if (options[index].id == state.selectedBase) {
                selectedIndex = index;
                break;
            }
        }
        var selected:Object = options[selectedIndex];
        state.selectedBase = selected.id;
        var selector:Object = state.selector;
        state.updatingOptions = true;
        try {
            selector.dataProvider = options;
            // ComboBox 估算高度时使用全局间距。用已排好的各行计算视口和滚动范围。
            var optionList:Object = selector.myScrollList;
            selector.scrollListHeight = Math.min(260, optionList.getContentLength());
            optionList.refreshVisuals();
            selector.selectedIndex = selectedIndex;
            selector.label = selected.label;
        } finally {
            state.updatingOptions = false;
        }
    }

    internal function onWeaponSelectionChanged(event:Object):void {
        var selector:Object = event.currentTarget;
        var state:Object = selector.parent;
        if (state.updatingOptions || !state.visible || !selector.selectedData) return;
        state.selectedBase = selector.selectedData.id;
        state.replaying = true;
        try {
            // 调回本页公开的原版呈现方法，保留标题、刷新及数量的既有顺序。
            state.owner.uiCppSetItems(state.firstGroup, state.secondGroup, state.firstGroupFirst);
        } finally {
            state.replaying = false;
        }
    }
}
