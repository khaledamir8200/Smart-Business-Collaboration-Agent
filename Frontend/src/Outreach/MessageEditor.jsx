
import React from "react";

function MessageEditor({
  message,
  setMessage,
  language,
  copied,
  onCopy,
  onClear
}) {
  return (
    <>
      <textarea
        className="field message-editor"
        dir={language === "AR" ? "rtl" : "ltr"}
        value={message}
        onChange={(e) => setMessage(e.target.value)}
      />

      <div className="row">
        <button className="btn pri" onClick={onCopy}>
          {copied ? "Copied ✓" : "Copy"}
        </button>

        <button className="btn" onClick={onClear}>
          Clear
        </button>
      </div>
    </>
  );
}

export default MessageEditor;
