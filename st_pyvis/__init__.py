import streamlit.components.v1 as components
import os

_absolute_path = os.path.dirname(os.path.abspath(__file__))
_st_pyvis = components.declare_component("st_pyvis", path=_absolute_path)

def st_pyvis(html_content, height=500, key=None):
    with open(os.path.join(_absolute_path, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_content + """
        <script>
          function sendMessageToStreamlitClient(type, data) {
              window.parent.postMessage({
                  isStreamlitMessage: true,
                  type: type,
                  ...data
              }, "*");
          }
          sendMessageToStreamlitClient("streamlit:setComponentReady", {apiVersion: 1});
          sendMessageToStreamlitClient("streamlit:setFrameHeight", {height: """ + str(height) + """});
          
          window.addEventListener('load', function() {
              setTimeout(function() {
                  if (typeof network !== 'undefined') {
                      network.on("click", function (params) {
                          if (params.nodes.length > 0) {
                              sendMessageToStreamlitClient("streamlit:setComponentValue", {value: params.nodes[0]});
                          }
                      });
                  }
              }, 500);
          });
        </script>
        """)
    return _st_pyvis(height=height, key=key)
