from flask import Flask, request, render_template_string, redirect
import sys
import io
import code
import contextlib
import traceback
import subprocess
import tempfile
import os
import time

app = Flask(__name__)

# ============================================================
# INDUS CMD 2027
# Developed by Indus-Search Corporation
# ============================================================

terminal_history = """===================================
        Indus CMD 2027
 Developed by Indus-Search Corporation
===================================
"""

# ============================================================
# LANGUAGE STATES
# ============================================================

python_attached = False
cpp_attached = False
html_attached = False
javascript_attached = False

# Persistent Python interpreter
python_console = code.InteractiveConsole()

# HTML / JavaScript buffers
html_buffer = ""
javascript_buffer = ""

# ============================================================
# INDUS NATIVE VARIABLES
# ============================================================

indus_variables = {}

# ============================================================
# C++ COMPILER
# ============================================================

GXX = (
    "/data/user/0/ru.iiec.pydroid3/files/"
    "aarch64-linux-android/bin/g++"
)

# ============================================================
# MAIN TERMINAL HTML
# ============================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>

<head>

<title>Indus CMD 2027</title>

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<style>

body {
    background-color: #0c0c0c;
    color: #ffffff;
    font-family: monospace;
    padding: 15px;
    margin: 0;
}

h2 {
    color: #00ff00;
    border-bottom: 1px solid #222;
    padding-bottom: 10px;
}

textarea {
    width: 100%;
    height: 400px;

    background-color: #000000;
    color: #00ff00;

    border: 1px solid #333;
    padding: 10px;

    font-family: monospace;
    box-sizing: border-box;

    font-size: 14px;
    border-radius: 4px;

    resize: vertical;
}

form {
    margin-top: 15px;
    display: flex;
    align-items: center;
}

.prompt {
    color: #00ff00;
    font-weight: bold;
    margin-right: 8px;
    font-size: 16px;
}

input {
    flex-grow: 1;

    background-color: #000000;
    color: #ffffff;

    border: 1px solid #555;

    padding: 10px;

    font-family: monospace;
    font-size: 14px;

    border-radius: 4px;
}

button {
    background-color: #222;
    color: #00ff00;

    border: 1px solid #00ff00;

    padding: 10px 20px;
    margin-left: 10px;

    font-family: monospace;
    font-weight: bold;

    border-radius: 4px;
    cursor: pointer;
}

</style>

</head>

<body>

<h2>💻 Indus CMD 2027 Web Console</h2>

<textarea readonly>{{ history }}</textarea>

<form method="POST">

<span class="prompt">{{ prompt }}</span>

<input
    type="text"
    name="command_input"
    autofocus
    autocomplete="off"
    placeholder="{{ placeholder }}"
>

<button type="submit">Send</button>

</form>

</body>

</html>
"""

# ============================================================
# PYTHON EXECUTION
# ============================================================

def run_python(command):

    output = io.StringIO()

    try:

        with contextlib.redirect_stdout(output), \
             contextlib.redirect_stderr(output):

            python_console.push(command)

    except Exception:

        traceback.print_exc(file=output)

    return output.getvalue()


# ============================================================
# C++ EXECUTION
# ============================================================

def run_cpp(cpp_code):

    temp_dir = tempfile.mkdtemp(
        prefix="indus_cpp_"
    )

    source_file = os.path.join(
        temp_dir,
        "indus_program.cpp"
    )

    executable_file = os.path.join(
        temp_dir,
        "indus_program"
    )

    try:

        with open(
            source_file,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(cpp_code)

        # ----------------------------------------------------
        # Check compiler
        # ----------------------------------------------------

        if not os.path.exists(GXX):

            return (
                "C++ compiler error:\n"
                "g++ was not found.\n"
                "Expected compiler:\n"
                + GXX
            )

        # ----------------------------------------------------
        # Compile
        # ----------------------------------------------------

        compile_result = subprocess.run(
            [
                GXX,
                source_file,
                "-o",
                executable_file
            ],
            capture_output=True,
            text=True
        )

        if compile_result.returncode != 0:

            return (
                "C++ compilation error:\n"
                + compile_result.stderr
            )

        # ----------------------------------------------------
        # Run
        # ----------------------------------------------------

        run_result = subprocess.run(
            [executable_file],
            capture_output=True,
            text=True,
            timeout=10
        )

        if run_result.returncode != 0:

            return (
                "C++ execution error:\n"
                + run_result.stderr
            )

        return (
            run_result.stdout
            + run_result.stderr
        )

    except subprocess.TimeoutExpired:

        return (
            "C++ program stopped: "
            "execution timed out."
        )

    except Exception as error:

        return (
            "C++ system error:\n"
            + str(error)
        )


# ============================================================
# HTML RESULT PAGE
# ============================================================

HTML_RUN_PAGE = """
<!DOCTYPE html>
<html>

<head>

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Indus HTML</title>

</head>

<body>

{{ html_code | safe }}

</body>

</html>
"""

# ============================================================
# HTML + JAVASCRIPT RESULT PAGE
# ============================================================

WEB_APP_PAGE = """
<!DOCTYPE html>
<html>

<head>

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Indus CMD Web Application</title>

</head>

<body>

{{ html_code | safe }}

{% if javascript_code %}

<script>
{{ javascript_code | safe }}
</script>

{% endif %}

</body>

</html>
"""


# ============================================================
# INDUS NATIVE LANGUAGE
# ============================================================

def process_indus_native(command):

    global indus_variables

    # ========================================================
    # paste(...)
    # ========================================================

    if command.startswith("paste(") and command.endswith(")"):

        value = command[6:-1].strip()

        # ----------------------------------------------------
        # Empty paste()
        # ----------------------------------------------------

        if not value:

            print("paste() requires a value.")
            return True

        # ----------------------------------------------------
        # Variable
        # ----------------------------------------------------

        if value in indus_variables:

            print(indus_variables[value])
            return True

        # ----------------------------------------------------
        # Quoted string
        # ----------------------------------------------------

        if (
            len(value) >= 2
            and (
                (
                    value[0] == '"'
                    and value[-1] == '"'
                )
                or
                (
                    value[0] == "'"
                    and value[-1] == "'"
                )
            )
        ):

            print(value[1:-1])
            return True

        # ----------------------------------------------------
        # Number / plain value
        # ----------------------------------------------------

        print(value)

        return True

    # ========================================================
    # /text(...)
    #
    # Kept as your original Indus CMD-style text command.
    # ========================================================

    if command.startswith("/text(") and command.endswith(")"):

        value = command[6:-1].strip()

        if not value:

            print("text() requires a value.")
            return True

        if value in indus_variables:

            print(indus_variables[value])
            return True

        if (
            len(value) >= 2
            and (
                (
                    value[0] == '"'
                    and value[-1] == '"'
                )
                or
                (
                    value[0] == "'"
                    and value[-1] == "'"
                )
            )
        ):

            print(value[1:-1])
            return True

        print(value)

        return True

    # ========================================================
    # VARIABLE ASSIGNMENT
    # ========================================================

    if "=" in command and not command.startswith("/"):

        name, value = command.split("=", 1)

        name = name.strip()
        value = value.strip()

        if not name:

            return False

        if (
            len(value) >= 2
            and (
                (
                    value[0] == '"'
                    and value[-1] == '"'
                )
                or
                (
                    value[0] == "'"
                    and value[-1] == "'"
                )
            )
        ):

            value = value[1:-1]

        elif value in indus_variables:

            value = indus_variables[value]

        indus_variables[name] = value

        print(
            f'{name} = "{value}"'
        )

        return True

    # ========================================================
    # /clear
    # ========================================================

    if command == "/clear":

        return "CLEAR"

    # ========================================================
    # clear()
    # ========================================================

    if command == "clear()":

        return "CLEAR"

    # ========================================================
    # /wait(...)
    # ========================================================

    if command.startswith("/wait(") and command.endswith(")"):

        value = command[6:-1].strip()

        try:

            seconds = float(value)

            if seconds < 0:

                print("Wait value cannot be negative.")

            else:

                time.sleep(seconds)

                print(
                    f"Waited {seconds} seconds."
                )

        except ValueError:

            print("Invalid wait value.")

        return True

    # ========================================================
    # wait(...)
    # ========================================================

    if command.startswith("wait(") and command.endswith(")"):

        value = command[5:-1].strip()

        try:

            seconds = float(value)

            if seconds < 0:

                print("Wait value cannot be negative.")

            else:

                time.sleep(seconds)

        except ValueError:

            print("Invalid wait value.")

        return True

    return False


# ============================================================
# INDUS CMD COMMAND PROCESSOR
# ============================================================

def process_indus_command(command):

    global terminal_history
    global python_attached
    global cpp_attached
    global html_attached
    global javascript_attached
    global html_buffer
    global javascript_buffer

    # ========================================================
    # HELP
    # ========================================================

    if command == "/command <Help>":

        print("Available Commands:")

        print("/command <Help>")
        print("/command <Version>")
        print("/command <Exit>")

        print("/command <Colour#Enterthecolour>")

        print("/Show<Matrix>")

        print("/Open<Amazon>")
        print("/Open<Flipkart>")
        print("/Open<Myntra>")
        print("/Open<eBay>")
        print("/Open<Walmart>")
        print("/OpenURL<~Entertheurlhere~>")

        print("/Open<MathsAdvancedClass9cbse>")

        print("/Open<Google>")
        print("/Open<YouTube>")
        print("/Open<Microsoft>")

        print()

        print("Indus CMD 2027 Language Commands:")

        print("/Attach<#$Python$#>")
        print("/Detach<#$Python$#>")

        print("/Attach<#$C++$#>")
        print("/Detach<#$C++$#>")

        print("/Attach<#$HTML$#>")
        print("/Detach<#$HTML$#>")

        print("/Attach<#$JavaScript$#>")
        print("/Detach<#$JavaScript$#>")

        print()

        print("HTML Commands:")

        print("/HTML<Run>")
        print("/HTML<Clear>")

        print()

        print("JavaScript Commands:")

        print("/JavaScript<Run>")
        print("/JavaScript<Clear>")

        print()

        print("Indus Native Commands:")

        print('/text("Hello World!")')
        print('text = "Hello World!"')
        print("paste(text)")
        print('paste("Hello World!")')
        print("clear()")
        print("wait(2)")

    # ========================================================
    # VERSION
    # ========================================================

    elif command == "/command <Version>":

        print("Indus CMD 2027")
        print("Based on Indus CMD v0.1")

    # ========================================================
    # PYTHON ATTACH
    # ========================================================

    elif command == "/Attach<#$Python$#>":

        if python_attached:

            print("Python is already attached!")

        else:

            print("Attaching Python....")
            print("Python attached...")

            python_attached = True

            print(
                ">>> Python interpreter started and running "
                "with Indus CMD and Python interpreter!"
            )

    # ========================================================
    # PYTHON DETACH
    # ========================================================

    elif command == "/Detach<#$Python$#>":

        if python_attached:

            python_attached = False

            print("Python interpreter stopped.")
            print("Python detached from Indus CMD.")

        else:

            print("Python is not attached.")

    # ========================================================
    # C++ ATTACH
    # ========================================================

    elif command == "/Attach<#$C++$#>":

        if cpp_attached:

            print("C++ is already attached!")

        else:

            print("Attaching C++....")
            print("C++ attached...")

            cpp_attached = True

            print(
                "$> C++ compiler attached and running "
                "with Indus CMD and C++!"
            )

            print("$> Compiler: g++")

            try:

                test = subprocess.run(
                    [
                        GXX,
                        "--version"
                    ],
                    capture_output=True,
                    text=True
                )

                if test.returncode == 0:

                    print()
                    print(test.stdout.strip())

                else:

                    print(
                        "C++ compiler could not be started."
                    )

            except Exception:

                print(
                    "C++ compiler could not be started."
                )

    # ========================================================
    # C++ DETACH
    # ========================================================

    elif command == "/Detach<#$C++$#>":

        if cpp_attached:

            cpp_attached = False

            print("C++ compiler stopped.")
            print("C++ detached from Indus CMD.")

        else:

            print("C++ is not attached.")

    # ========================================================
    # HTML ATTACH
    # ========================================================

    elif command == "/Attach<#$HTML$#>":

        if html_attached:

            print("HTML is already attached!")

        else:

            print("Attaching HTML....")
            print("HTML attached...")

            html_attached = True
            html_buffer = ""

            print(
                "#> HTML renderer attached and running "
                "with Indus CMD and HTML!"
            )

    # ========================================================
    # HTML DETACH
    # ========================================================

    elif command == "/Detach<#$HTML$#>":

        if html_attached:

            html_attached = False
            html_buffer = ""

            print("HTML renderer stopped.")
            print("HTML detached from Indus CMD.")

        else:

            print("HTML is not attached.")

    # ========================================================
    # JAVASCRIPT ATTACH
    # ========================================================

    elif command == "/Attach<#$JavaScript$#>":

        if not html_attached:

            print("HTML must be attached first.")

        elif javascript_attached:

            print("JavaScript is already attached!")

        else:

            print("Attaching JavaScript....")
            print("JavaScript attached...")

            javascript_attached = True
            javascript_buffer = ""

            print(
                "JS> JavaScript engine attached and running "
                "with Indus CMD and JavaScript!"
            )

            print(
                "JS> JavaScript will execute in your browser."
            )

    # ========================================================
    # JAVASCRIPT DETACH
    # ========================================================

    elif command == "/Detach<#$JavaScript$#>":

        if javascript_attached:

            javascript_attached = False
            javascript_buffer = ""

            print("JavaScript stopped.")
            print("JavaScript detached from Indus CMD.")

        else:

            print("JavaScript is not attached.")

    # ========================================================
    # HTML RUN
    # ========================================================

    elif command == "/HTML<Run>":

        if not html_attached:

            print("HTML is not attached.")

        elif not html_buffer.strip():

            print("HTML buffer is empty.")

        else:

            return (
                "HTML",
                html_buffer
            )

    # ========================================================
    # HTML CLEAR
    # ========================================================

    elif command == "/HTML<Clear>":

        if html_attached:

            html_buffer = ""

            print("HTML buffer cleared.")

        else:

            print("HTML is not attached.")

    # ========================================================
    # JAVASCRIPT RUN
    # ========================================================

    elif command == "/JavaScript<Run>":

        if not javascript_attached:

            print("JavaScript is not attached.")

        elif not html_buffer.strip():

            print("HTML buffer is empty.")

        else:

            return (
                "WEB",
                html_buffer,
                javascript_buffer
            )

    # ========================================================
    # JAVASCRIPT CLEAR
    # ========================================================

    elif command == "/JavaScript<Clear>":

        if javascript_attached:

            javascript_buffer = ""

            print("JavaScript buffer cleared.")

        else:

            print("JavaScript is not attached.")

    # ========================================================
    # COLOURS
    # ========================================================

    elif command == "/command <Colour#Red>":

        print("Theme changed to Red!")

    elif command == "/command <Colour#Green>":

        print("Theme changed to Green!")

    elif command == "/command <Colour#Yellow>":

        print("Theme changed to Yellow!")

    elif command == "/command <Colour#Blue>":

        print("Theme changed to Blue!")

    elif command == "/command     <Colour#Magenta>":

        print("Theme changed to Magenta!")

    elif command == "/command <Colour#Cyan>":

        print("Theme changed to Cyan!")

    elif command == "/command <Colour#White>":

        print("Theme changed to White!")

    elif command == "/command <Colour#Reset>":

        print("Theme reset!")

    # ========================================================
    # MATRIX
    # ========================================================

    elif command == "/Show<Matrix>":

        return (
            "MATRIX",
            None
        )

    # ========================================================
    # EXIT
    # ========================================================

    elif command == "/command <Exit>":

        print("Goodbye!")

        terminal_history = ""

    # ========================================================
    # SHOPPING WEBSITES
    # ========================================================

    elif command == "/Open<Amazon>":

        return redirect(
            "https://www.amazon.in"
        )

    elif command == "/Open<Flipkart>":

        return redirect(
            "https://www.flipkart.com"
        )

    elif command == "/Open<Myntra>":

        return redirect(
            "https://www.myntra.com"
        )

    elif command == "/Open<eBay>":

        return redirect(
            "https://www.ebay.com"
        )

    elif command == "/Open<Walmart>":

        return redirect(
            "https://www.walmart.com"
        )

    # ========================================================
    # OTHER WEBSITES
    # ========================================================

    elif command == "/Open<MathsAdvancedClass9cbse>":

        return redirect(
            "https://drive.google.com/file/d/"
            "1bdD4Sqe8XxLER3sGrB1IpE1cQ3moCspc/view?usp=drivesdk"
        )

    elif command == "/Open<Google>":

        return redirect(
            "https://google.com"
        )

    elif command == "/Open<YouTube>":

        return redirect(
            "https://youtube.com"
        )

    elif command == "/Open<Microsoft>":

        return redirect(
            "https://www.microsoft.com"
        )

    # ========================================================
    # OPEN ANY URL
    # ========================================================

    elif command.startswith("/OpenURL<~") and command.endswith("~>"):

        url = command[len("/OpenURL<~"):-2].strip()

        if url.startswith(("http://", "https://")):

            return redirect(url)

        else:

            print("Invalid URL!")

            print(
                "URL must start with "
                "http:// or https://"
            )

    # ========================================================
    # UNKNOWN
    # ========================================================

    else:

        print("Unknown command!")

    return None


# ============================================================
# MATRIX PAGE
# ============================================================

MATRIX_HTML = """
<!DOCTYPE html>
<html>

<head>

<title>Indus Matrix</title>

<style>

body {
    margin: 0;
    background: black;
    color: #00ff00;
    font-family: monospace;
    overflow: hidden;
}

#matrix {
    white-space: pre;
    font-size: 16px;
    line-height: 1.1;
}

</style>

</head>

<body>

<div id="matrix"></div>

<script>

const lines = [

"PROCESSING",
"PROCESSING",

"stsj5w8fxyxdruaiydcociyc5d5",

"6($57#-(')+:)+'-+*4#-(-__68'9+9'86))",

"jsuuFyd675dyixyy6558264001102035grghtcjfu",

"01010101011111010100000010001010111110",

"01010101011111010100000010001010111110",

"ACCESSING GLOBAL DATA",
"ACCESSING GLOBAL DATA",

"PROCESSING",
"PROCESSING",

"       ###              ",
"     ######             ",
"   #########       ##   ",
"  ####   ###     #####  ",
"   ###          ####    ",
"        ##             ",
"      ######           ",
"        ###            "

];

let shift = 0;

function animate() {

    document.getElementById("matrix").textContent =
        lines.map(
            line => " ".repeat(shift) + line
        ).join("\\n");

    shift++;

    if (shift > 20)
        shift = 0;
}

setInterval(animate, 100);

animate();

</script>

</body>

</html>
"""


# ============================================================
# WEB TERMINAL
# ============================================================

@app.route("/", methods=["GET", "POST"])
def web_terminal():

    global terminal_history
    global python_attached
    global cpp_attached
    global html_attached
    global javascript_attached
    global html_buffer
    global javascript_buffer

    if request.method == "POST":

        command_input = request.form.get(
            "command_input",
            ""
        ).strip()

        if command_input:

            # =================================================
            # INDUS CMD COMMANDS
            # =================================================

            if command_input.startswith("/"):

                # ------------------------------------------------
                # Native /text and other native commands that
                # begin with /
                # ------------------------------------------------

                if (
                    command_input.startswith("/text(")
                    or command_input == "/clear"
                    or command_input.startswith("/wait(")
                ):

                    captured_output = io.StringIO()

                    old_stdout = sys.stdout
                    sys.stdout = captured_output

                    try:

                        result = process_indus_native(
                            command_input
                        )

                    finally:

                        sys.stdout = old_stdout

                    if result == "CLEAR":

                        terminal_history = ""

                    elif result:

                        terminal_history += (
                            f"> {command_input}\n"
                            f"{captured_output.getvalue()}"
                        )

                    else:

                        terminal_history += (
                            f"> {command_input}\n"
                            "Unknown command!\n"
                        )

                else:

                    captured_output = io.StringIO()

                    old_stdout = sys.stdout
                    sys.stdout = captured_output

                    try:

                        result = process_indus_command(
                            command_input
                        )

                    finally:

                        sys.stdout = old_stdout

                    # ------------------------------------------------
                    # MATRIX
                    # ------------------------------------------------

                    if (
                        isinstance(result, tuple)
                        and result[0] == "MATRIX"
                    ):

                        return render_template_string(
                            MATRIX_HTML
                        )

                    # ------------------------------------------------
                    # HTML
                    # ------------------------------------------------

                    elif (
                        isinstance(result, tuple)
                        and result[0] == "HTML"
                    ):

                        return render_template_string(
                            HTML_RUN_PAGE,
                            html_code=result[1]
                        )

                    # ------------------------------------------------
                    # HTML + JAVASCRIPT
                    # ------------------------------------------------

                    elif (
                        isinstance(result, tuple)
                        and result[0] == "WEB"
                    ):

                        return render_template_string(
                            WEB_APP_PAGE,
                            html_code=result[1],
                            javascript_code=result[2]
                        )

                    # ------------------------------------------------
                    # REDIRECT
                    # ------------------------------------------------

                    elif result is not None:

                        return result

                    # ------------------------------------------------
                    # NORMAL OUTPUT
                    # ------------------------------------------------

                    else:

                        printed_output = (
                            captured_output.getvalue()
                        )

                        terminal_history += (
                            f"> {command_input}\n"
                            f"{printed_output}"
                        )

            # =================================================
            # JAVASCRIPT MODE
            # =================================================

            elif javascript_attached:

                javascript_buffer += (
                    command_input
                    + "\n"
                )

                terminal_history += (
                    f"JS> {command_input}\n"
                )

            # =================================================
            # HTML MODE
            # =================================================

            elif html_attached:

                html_buffer += (
                    command_input
                    + "\n"
                )

                terminal_history += (
                    f"#> {command_input}\n"
                )

            # =================================================
            # PYTHON MODE
            # =================================================

            elif python_attached:

                printed_output = run_python(
                    command_input
                )

                terminal_history += (
                    f">>> {command_input}\n"
                    f"{printed_output}"
                )

            # =================================================
            # C++ MODE
            # =================================================

            elif cpp_attached:

                printed_output = run_cpp(
                    command_input
                )

                terminal_history += (
                    f"$> {command_input}\n"
                    f"{printed_output}"
                )

            # =================================================
            # INDUS NATIVE LANGUAGE
            # =================================================

            else:

                captured_output = io.StringIO()

                old_stdout = sys.stdout
                sys.stdout = captured_output

                try:

                    result = process_indus_native(
                        command_input
                    )

                finally:

                    sys.stdout = old_stdout

                if result == "CLEAR":

                    terminal_history = ""

                elif result:

                    terminal_history += (
                        f"> {command_input}\n"
                        f"{captured_output.getvalue()}"
                    )

                else:

                    terminal_history += (
                        f"> {command_input}\n"
                        "Unknown command!\n"
                    )

    # =========================================================
    # PROMPT
    # =========================================================

    if javascript_attached:

        prompt = "JS>"

        placeholder = (
            "JavaScript code, or /JavaScript<Run>..."
        )

    elif html_attached:

        prompt = "#>"

        placeholder = (
            "HTML code, or /HTML<Run>..."
        )

    elif cpp_attached:

        prompt = "$>"

        placeholder = (
            "Enter C++ code..."
        )

    elif python_attached:

        prompt = ">>>"

        placeholder = (
            "Python code, or /Indus CMD command..."
        )

    else:

        prompt = ">"

        placeholder = (
            "Indus CMD command or native code..."
        )

    return render_template_string(
        HTML_TEMPLATE,
        history=terminal_history,
        prompt=prompt,
        placeholder=placeholder
    )


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":

    print("===================================")
    print("        Indus CMD 2027")
    print(" Developed by Indus-Search Corporation")
    print("===================================")

    app.run(
        host="0.0.0.0",
        port=8080,
        debug=True
    )