// 独立 AVM2 没有 Scaleform 显示树。这里只模拟筛选器调用的显示、事件和目录接口。
package flash.display {
    public dynamic class MovieClip {
        public var name:String;
        public var parent:MovieClip;
        public var visible:Boolean = true;
        public var x:Number = 0;
        public var y:Number = 0;
        public var width:Number = 160;
        private var children:Array = [];

        public function getChildByName(childName:String):Object {
            for each (var child:Object in children) {
                if (child.name == childName) return child;
            }
            return null;
        }

        public function addChild(child:Object):Object {
            children.push(child);
            child.parent = this;
            return child;
        }
        public function removeChild(child:Object):Object {
            children.splice(children.indexOf(child), 1);
            child.parent = null;
            return child;
        }
    }
}
package codo.shared {
    public dynamic class comboBox {
        public static const EVT_CHANGE:String = "evt_change";
        public var myScrollList:Object;
        public var myLabel:Object = {x:14, y:3, height:22, scaleX:1, scrollRect:null};
        // 终版 codo.component.ComboBox.DEFAULT_LIST_WIDTH，独立于收起控件的 width。
        public var listWidth:Number = 240;
        public var selectedData:Object;
        public var scrollListHeight:Number;
        public var refreshedHeight:Number;
        private var options:Array = [];
        private var contentHeight:Number;
        private var selection:int;
        private var listeners:Array = [];

        public function comboBox() {
            myScrollList = {settings:{itemPadding:10}, getContentLength:getContentLength, refreshVisuals:refreshVisuals};
        }
        public function get dataProvider():Array { return options; }
        public function set dataProvider(value:Array):void {
            options = value;
            // 原版行高 35，只有相邻两行之间有间距。
            contentHeight = options.length * 35 + Math.max(0, options.length - 1) * myScrollList.settings.itemPadding;
        }
        private function getContentLength():Number { return contentHeight; }
        private function refreshVisuals():void { refreshedHeight = scrollListHeight; }
        public function get selectedIndex():int { return selection; }
        public function set selectedIndex(value:int):void {
            selection = value;
            selectedData = dataProvider[value];
            // 刷新候选项时也发出回调，验证程序设置选中项不会二次重绘。
            for each (var listener:Function in listeners) listener({currentTarget:this, target:this});
        }
        public function addEventListener(eventType:String, listener:Function,
                                         useCapture:Boolean = false, priority:int = 0,
                                         weakReference:Boolean = false):void {
            if (eventType == EVT_CHANGE) listeners.push(listener);
        }
        public function removeEventListener(eventType:String, listener:Function):void {
            if (eventType == EVT_CHANGE) listeners.splice(listeners.indexOf(listener), 1);
        }
        public function choose(value:int):void {
            selectedIndex = value;
        }
    }
}
package codo.views {
    public dynamic class MarketplaceView {}
    public dynamic class LoadoutSelectionView {}
}
package codo.common {
    public class CFunctionCommonContainer {
        public static var catalog:Object = {};
        public static function GetItemInfo(itemID:int):Object { return catalog[itemID]; }
    }
}
package codo.utils {
    public class LocalizeUtil {
        public static var translations:Object = {};
        // 模拟终版 TextField 对 @键的翻译，已是显示文案的字符串原样返回。
        public static function localize(text:String):String {
            if (text == null) return "";
            return translations.hasOwnProperty(text) ? translations[text] : text;
        }
    }
}

// 命令行宿主先初始化显示树替身和目录替身，再加载电影中的 ABC。
trace("weapon filter fixture loaded");
