// 在 Tamarin 执行电影交付的同一段 ABC。网格只记录原生调用的参数和物品对象。
import codo.common.CFunctionCommonContainer;
import codo.utils.LocalizeUtil;
import codo.views.LoadoutSelectionView;
import codo.views.MarketplaceView;
import flash.display.MovieClip;

function requireState(matches:Boolean, message:String):void {
    if (!matches) throw new Error(message);
}

function createPage(page:Object, marketplace:Boolean):Object {
    var controls:Object = new MovieClip();
    controls.mySecondaryFilterSelector = {x:100, y:8, width:140};
    page.myMarketplaceControls = controls;
    var category:Object = {slot:"primary", subcategoryStates:["all"]};
    category.getData = function():Object { return {id:category.slot}; };
    var sidebar:Object = {currentCategory:category, categories:[category], selected:0};
    sidebar.getListData = function():Array { return sidebar.categories; };
    sidebar.getSelectedIndex = function():int { return sidebar.selected; };
    page.myFilter = sidebar;
    page.renderCount = 0;
    page.myScrollGrid = {
        setItemsData:function(...params):void { page.renderCount++; page.drawn = params; },
        setItemsDataCustom:function(groups:Array):void { page.customGroups = groups; }
    };
    page.uiCppSetItems = function(owned:Array, unowned:Array, ownedFirst:Boolean):void {
        if (marketplace) setItemsData(page, owned, unowned, ownedFirst, true, "owned", "unowned");
        else setItemsData(page, owned, unowned, ownedFirst);
    };
    return page;
}

function filterBox(page:Object):Object {
    return page.myMarketplaceControls.getChildByName("baseWeaponFilter");
}

function indexOfFamily(selector:Object, familyID:int):int {
    for (var index:int = 0; index < selector.dataProvider.length; index++) {
        if (selector.dataProvider[index].id == familyID) return index;
    }
    throw new Error("Missing native family ID " + familyID);
}

function requireHeaderBounds(page:Object):void {
    var state:Object = filterBox(page);
    var selector:Object = state.selector;
    var anchor:Object = page.myMarketplaceControls.mySecondaryFilterSelector;
    requireState(state.x == anchor.x - 40 && state.y == anchor.y &&
                 selector.width == anchor.width + 40 && state.x + selector.width == anchor.x + anchor.width,
                 "Widen only to the left of the native anchor");
    var label:Object = selector.myLabel;
    var clip:Object = label.scrollRect;
    requireState(clip != null && clip.x == 0 && clip.y == 0 &&
                 clip.width == selector.width - label.x - 4 && clip.height == label.height,
                 "Clip the header text in its local coordinates with four units of right padding");
    requireState(!selector.scrollRect && selector.listWidth == 240, "Keep the expanded selector outside the text clip");
}

function checkHeaderLayout(page:Object):void {
    var base:Object = {id:10008, baseID:0, type:"wea", name:"BPR2000"};
    var tech:Object = {id:17132, baseID:0, type:"wea", name:"BPR2000 Tech"};
    page.uiCppSetItems([tech], [base], true);
    requireHeaderBounds(page);
    var selector:Object = filterBox(page).selector;
    selector.choose(indexOfFamily(selector, 17132));
    requireState(selector.selectedData.label === "BPR2000 Tech" && page.drawn[0][0] === tech,
                 "BPR2000 Tech remains selectable with its complete label");
    requireHeaderBounds(page);
    selector.choose(indexOfFamily(selector, 10008));
    requireState(selector.selectedData.label === "BPR2000" && page.drawn[1][0] === base,
                 "Switch back to the shorter BPR2000 model name");
    requireHeaderBounds(page);
    var anchor:Object = page.myMarketplaceControls.mySecondaryFilterSelector;
    anchor.x = 178;
    anchor.y = 15;
    anchor.width = 158;
    selector.myLabel.x = 21;
    selector.myLabel.height = 27;
    for (var refresh:int = 0; refresh < 2; refresh++) {
        page.uiCppSetItems([tech], [base], true);
        requireState(filterBox(page).selector === selector, "Refresh must reuse the page's selector");
        requireHeaderBounds(page);
    }
}

function checkOptionListLayout(page:Object):void {
    var families:Array = [];
    for (var model:int = 1; model <= 7; model++) {
        families.push({id:40000 + model, baseID:0, type:"wea", name:"Model " + model});
    }
    // 加上“全部基础款”，7 项按 2 单位间距排到 257，8 项超过 260 的上限。
    for each (var familyCount:int in [6, 7, 6]) {
        page.uiCppSetItems(families.slice(0, familyCount), [], true);
        var selector:Object = filterBox(page).selector;
        var expectedHeight:int = familyCount == 6 ? 257 : 260;
        requireState(selector.refreshedHeight == expectedHeight, "Unexpected refreshed height for " + familyCount + " families");
    }
}

function localizedModel(identifier:int, localizationKey:String, displayName:String):Object {
    LocalizeUtil.translations[localizationKey] = displayName;
    return {id:identifier, baseID:0, type:"wea", name:localizationKey};
}

function expectedOptionOrder(selector:Object, expected:Array):void {
    var ids:Array = [];
    for each (var option:Object in selector.dataProvider) ids.push(option.id);
    requireState(ids.join(",") == expected.join(","), "Unexpected order by displayed model name: " + ids);
}

function checkNaturalOrder(page:Object):void {
    // 真实本地化键与显示顺序不同，例如 VECTOR 显示为「短剑」，TYPE95TECH 显示为「97式」。
    var shortSword:Object = localizedModel(10010, "@SF_WEAPON_VECTOR_MP_NAME", "短剑");
    var type97:Object = localizedModel(12659, "@SF_WEAPON_TYPE95TECH_MP_NAME", "97式");
    var magnum:Object = localizedModel(10059, "@SF_WEAPON_MAGNUMNCM_MP_NAME", ".44马格南");
    var javelin:Object = localizedModel(10043, "@SF_WEAPON_JAVELIN_MP_NAME", '"标枪"导弹');
    var honeyBadger:Object = localizedModel(18841, "@SF_WEAPON_HONEYBADGER_MP_NAME", "AAC");
    var m4:Object = localizedModel(10001, "@SF_WEAPON_M4_MP_NAME", "M4A1");
    var tech:Object = localizedModel(10996, "@SF_WEAPON_M4A1TECHCOMMON_MP_NAME", "M4A1 Tech");
    var m16:Object = localizedModel(10006, "@SF_WEAPON_M16_MP_NAME", "M16A4");
    var m21:Object = localizedModel(10051, "@SF_WEAPON_M21EBR_MP_NAME", "M21 EBR");
    var carbon:Object = {id:11913, baseID:10001, type:"wea", name:"M4A1 Carbon"};
    // 同名不同 ID 的合成夹具，故意先给较大 ID，让次排序可观察。
    var duplicate:Object = localizedModel(90001, "@TEST_DUPLICATE", "M4A1");
    var first:Array = [shortSword, m21, duplicate, carbon, tech, javelin];
    var second:Array = [m16, honeyBadger, type97, m4, magnum];
    var expected:Array = [0, 10059, 12659, 18841, 10001, 90001, 10996, 10006, 10051, 10043, 10010];
    page.uiCppSetItems(first, second, false);
    var selector:Object = filterBox(page).selector;
    expectedOptionOrder(selector, expected);
    requireState(page.drawn[0] === first && page.drawn[1] === second, "Sorting options replaced the item arrays");
    requireState(first[0] === shortSword && first[1] === m21 && second[0] === m16 && second[4] === magnum,
                 "Sorting options reordered the original cards");
    requireState(LocalizeUtil.localize(selector.dataProvider[1].label) === ".44马格南" &&
                 LocalizeUtil.localize(selector.dataProvider[9].label) === '"标枪"导弹',
                 "Display labels lost their punctuation");
    selector.choose(indexOfFamily(selector, 10001));
    requireState(page.drawn[0].length == 1 && page.drawn[0][0] === carbon &&
                 page.drawn[1].length == 1 && page.drawn[1][0] === m4, "Same-named ID leaked into selected family");
    // 价格排序回传新的卡片顺序，选项保留型号顺序，筛选结果服从原生传回的卡片顺序。
    var priceSorted:Array = [m4, duplicate, magnum, m16, tech, carbon];
    var remaining:Array = [javelin, m21, shortSword, honeyBadger, type97];
    page.uiCppSetItems(priceSorted, remaining, true);
    expectedOptionOrder(selector, expected);
    requireState(selector.dataProvider[selector.selectedIndex].id === 10001 &&
                 page.drawn[0].length == 2 && page.drawn[0][0] === m4 && page.drawn[0][1] === carbon &&
                 page.drawn[1].length == 0, "Native price sort lost the selected family or card order");
    selector.choose(0);
    requireState(page.drawn[0] === priceSorted && page.drawn[1] === remaining,
                 "All must restore the full native price-sorted groups");
}

function checkM4Families(page:Object):void {
    var m4:Object = {id:10001, baseID:0, type:"wea", name:"M4A1"};
    var tech:Object = {id:10996, baseID:0, type:"wea", name:"M4A1 Tech"};
    var collector:Object = {id:10053, baseID:10996, type:"wea", name:"M4A1 Tech 典藏版"};
    var destiny:Object = {id:16141, baseID:10996, type:"wea", name:"天命"};
    var carbon:Object = {id:11913, baseID:10001, type:"wea", name:"M4A1 Carbon"};
    var first:Array = [m4, collector, carbon];
    var second:Array = [destiny, tech];
    page.uiCppSetItems(first, second, true);
    var selector:Object = filterBox(page).selector;
    requireState(selector.width == 180 && selector.listWidth == 240, "Use 180-unit header and native 240-unit open list");
    requireState(selector.dataProvider.length == 3, "Expected All plus two distinct M4 families");
    var standardIndex:int = indexOfFamily(selector, 10001);
    var techIndex:int = indexOfFamily(selector, 10996);
    requireState(selector.dataProvider[standardIndex].label === "M4A1" &&
                 selector.dataProvider[techIndex].label === "M4A1 Tech", "Both full native labels must be present");
    selector.choose(standardIndex);
    requireState(page.drawn[0].length == 2 && page.drawn[0][0] === m4 && page.drawn[0][1] === carbon &&
                 page.drawn[1].length == 0, "M4A1 selection includes Carbon and excludes Tech weapons");
    selector.choose(techIndex);
    requireState(page.drawn[0].length == 1 && page.drawn[0][0] === collector && page.drawn[1].length == 2 &&
                 page.drawn[1][0] === destiny && page.drawn[1][1] === tech, "Tech, Collector and Destiny must stay together");
    CFunctionCommonContainer.catalog[10996] = tech;
    page.uiCppSetItems(first, [destiny], true);
    requireState(selector.label === "M4A1 Tech" && page.drawn[0][0] === collector && page.drawn[1][0] === destiny,
                 "Without the Tech base card the catalog must still provide the full selected name");
}

var baseG37:Object = {id:10150, baseID:0, type:"wea", name:"G37H"};
var g37Executioner:Object = {id:11722, baseID:10150, type:"wea", name:"G37H-处决者"};
var g37Brick:Object = {id:13135, baseID:10150, type:"wea", name:"G37H 积木"};
var an94Hunter:Object = {id:13540, baseID:10149, type:"wea", name:"星际-猎手"};
var baseAN94:Object = {id:10149, baseID:0, type:"wea", name:"AN94"};
var missingMapping:Object = {id:0, baseID:0, type:"wea", name:"unknown"};
var otherItem:Object = {id:11722, baseID:10150, type:"wat", name:"attachment"};
CFunctionCommonContainer.catalog[10149] = baseAN94;
var owned:Array = [g37Executioner, an94Hunter, baseG37];
var unowned:Array = [missingMapping, otherItem, g37Brick];
var market:Object = createPage(new MarketplaceView(), true);
var warehouse:Object = createPage(new LoadoutSelectionView(), false);

for each (var page:Object in [market, warehouse]) {
    page.uiCppSetItems(owned, unowned, false);
    var selector:Object = filterBox(page).selector;
    requireState(page.drawn[0] === owned && page.drawn[1] === unowned, "All must keep the native arrays");
    requireState(selector.dataProvider.length == 3, "Deduplicate families across both groups");
    requireState(selector.dataProvider[indexOfFamily(selector, 10149)].label == "AN94", "Use base item name");
    selector.choose(indexOfFamily(selector, 10150));
    requireState(page.renderCount == 2, "Expected one redraw per user choice");
    requireState(page.drawn[0].length == 2 && page.drawn[0][0] === g37Executioner &&
                 page.drawn[0][1] === baseG37, "Filter preserves base, variant, order and item identity");
    requireState(page.drawn[1].length == 1 && page.drawn[1][0] === g37Brick, "Filter second group independently");
    requireState(page.drawn[2] === false && owned.length == 3 && unowned.length == 3,
                 "Group ordering and source arrays changed");
    if (page === market) requireState(page.drawn.length == 6 && page.drawn[5] == "unowned", "Shop headers");
    else requireState(page.drawn.length == 3, "Inventory grid defaults");
    selector.choose(indexOfFamily(selector, 10149));
    requireState(page.drawn[0][0] === an94Hunter && page.drawn[1].length == 0, "Non-prefix variant and empty group");
}
var marketSelector:Object = filterBox(market).selector;
marketSelector.choose(0);
requireState(market.drawn[0] === owned && market.drawn[1] === unowned, "All restores original groups");
requireState(warehouse.drawn[0].length == 1, "Changing shop selection affected inventory");
marketSelector.choose(indexOfFamily(marketSelector, 10150));
market.uiCppSetItems([g37Brick, g37Executioner], [], true);
requireState(market.drawn[0][0] === g37Brick && market.drawn[2] === true, "Refresh preserves family and new sort order");
market.uiCppSetItems([an94Hunter], [], false);
requireState(marketSelector.selectedIndex == 0 && market.drawn[0][0] === an94Hunter, "Removed family resets");
market.uiCppSetItems(owned, unowned, true);
marketSelector.choose(indexOfFamily(marketSelector, 10150));
market.myFilter.currentCategory.subcategoryStates = ["sniper"];
market.uiCppSetItems(owned, unowned, true);
requireState(marketSelector.selectedIndex == 0 && market.drawn[0] === owned, "Reset on category switch");
market.myFilter.currentCategory.slot = "character";
market.uiCppSetItems([], [], false);
requireState(!filterBox(market), "Hide filter outside weapon categories");
var beforeClick:int = market.renderCount;
marketSelector.choose(0);
requireState(market.renderCount == beforeClick, "Detached control repainted the page");
warehouse.myFilter.categories = [];
warehouse.uiCppSetItems([], [], false);
requireState(!filterBox(warehouse), "Empty inventory category clears selector");
market.myFilter.currentCategory.slot = "sword";
market.uiCppSetItems(owned, [], false);
requireState(filterBox(market) != null, "Melee filter");
var custom:Array = [{id:"special"}];
setItemsDataCustom(market, custom);
requireState(!filterBox(market) && market.customGroups === custom, "Custom shop forwarded unchanged");
checkM4Families(createPage(new MarketplaceView(), true));
checkM4Families(createPage(new LoadoutSelectionView(), false));
checkNaturalOrder(createPage(new MarketplaceView(), true));
checkNaturalOrder(createPage(new LoadoutSelectionView(), false));
checkHeaderLayout(createPage(new MarketplaceView(), true));
checkHeaderLayout(createPage(new LoadoutSelectionView(), false));
checkOptionListLayout(createPage(new MarketplaceView(), true));
checkOptionListLayout(createPage(new LoadoutSelectionView(), false));
trace("weapon filter scenarios passed");
