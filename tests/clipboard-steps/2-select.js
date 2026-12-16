// content: select the paragraph
document.defaultView.getSelection().selectAllChildren(document.getElementById("p"));
return String(document.defaultView.getSelection());
