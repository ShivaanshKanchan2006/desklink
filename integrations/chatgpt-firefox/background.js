browser.runtime.onMessage.addListener((msg,sender) => {
  if (!sender.url || !sender.url.startsWith("https://chatgpt.com/") || msg?.type !== "response-ended" || typeof msg.key !== "string" || !/^[0-9a-f-]{36}$/.test(msg.key)) return;
  return browser.runtime.sendNativeMessage("com.desklink.chatgpt",{type:"response-ended",key:msg.key}).catch(()=>({ok:false}));
});
