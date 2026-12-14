*** Settings ***
Library           SeleniumLibrary
Library           AppServerLibrary.py
Suite Setup       Start Server And Browser
Suite Teardown    Stop Browser And Server
Test Setup        Reset To Home Page

*** Variables ***
${BASE_URL}       ${EMPTY}

*** Test Cases ***
Playing Against AI Updates Scoreboard Arena History And Ends Cleanly
    Page Should Contain    Kivi, Paperi, Sakset
    Click Element    css:button[data-mode="b"]
    Location Should Contain    /peli
    Page Should Contain    Pelitilanne: 0 - 0
    Page Should Contain    Valitse siirtosi
    Verify Hand Gesture Images Loaded

    Click Element    css:button[name="move"][value="k"]
    Wait Until Page Contains    Tekoäly voitti!    timeout=5s
    Page Should Contain    Pelitilanne: 0 - 1
    Wait Until Element Is Visible    css:[data-arena-p1="k"]    timeout=5s
    Wait Until Element Is Visible    css:[data-arena-p2="p"]    timeout=5s
    Element Should Be Visible    css:[data-vs-arena].is-clashing
    Verify Images Loaded    css:[data-vs-arena] img    2
    Element Should Be Visible    css:[data-history-round="1"]

    Click Element    css:button[name="move"][value="k"]
    Wait Until Page Contains    Pelaaja 1 voitti!    timeout=5s
    Page Should Contain    Pelitilanne: 1 - 1
    Element Should Be Visible    css:[data-history-round="2"]

    Click Button    Lopeta peli
    Wait Until Page Contains    Kiitos!    timeout=5s
    Page Should Contain    Pelitilanne: 1 - 1
    Page Should Not Contain Element    css:button[name="move"]

    Click Link    Vaihda pelimuotoa
    Wait Until Page Contains    Valitse pelimuoto    timeout=5s
    Page Should Contain    Ihmistä vastaan

Hot Seat PvP Hides Player One Move Until Player Two Submits
    Click Element    css:button[data-mode="a"]
    Location Should Contain    /peli
    Page Should Contain    Ensimmäisen pelaajan vuoro
    Page Should Contain    Pelitilanne: 0 - 0

    Click Element    css:button[name="move"][value="k"]
    Wait Until Page Contains    Toisen pelaajan vuoro    timeout=5s
    Page Should Contain    Pelitilanne: 0 - 0
    Page Should Not Contain Element    css:[data-arena-p1]

    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelaaja 2 voitti!    timeout=5s
    Page Should Contain    Ensimmäisen pelaajan vuoro
    Page Should Contain    Pelitilanne: 0 - 1
    Wait Until Element Is Visible    css:[data-arena-p1="k"]    timeout=5s
    Wait Until Element Is Visible    css:[data-arena-p2="p"]    timeout=5s
    Element Should Be Visible    css:[data-history-round="1"]

    Click Button    Lopeta peli
    Wait Until Page Contains    Kiitos!    timeout=5s
    Click Button    Uusi peli
    Wait Until Page Contains    Pelitilanne: 0 - 0    timeout=5s
    Page Should Not Contain    Kiitos!
    Page Should Not Contain Element    css:[data-history-round="1"]

Playing Against Improved AI Resolves Round Correctly
    Click Element    css:button[data-mode="c"]
    Location Should Contain    /peli
    Page Should Contain    Parannettua tekoälyä vastaan
    Page Should Contain    Vähintään 3 voittoa ja 2 voiton johto
    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelaaja 1 voitti!    timeout=5s
    Page Should Contain    Pelitilanne: 1 - 0
    Wait Until Element Is Visible    css:[data-arena-p1="p"]    timeout=5s
    Wait Until Element Is Visible    css:[data-arena-p2="k"]    timeout=5s

Game Ends Only With At Least Three Wins And Two Win Lead
    Click Element    css:button[data-mode="c"]
    Location Should Contain    /peli

    # Reach 2 - 2 (p wins against k, s loses against k)
    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelitilanne: 1 - 0    timeout=5s
    Click Element    css:button[name="move"][value="s"]
    Wait Until Page Contains    Pelitilanne: 1 - 1    timeout=5s
    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelitilanne: 2 - 1    timeout=5s
    Click Element    css:button[name="move"][value="s"]
    Wait Until Page Contains    Pelitilanne: 2 - 2    timeout=5s

    # 3 - 2 must not end the game yet
    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelitilanne: 3 - 2    timeout=5s
    Page Should Not Contain    Kiitos!
    Element Should Be Visible    css:button[name="move"][value="p"]

    # 4 - 2 ends the game automatically
    Click Element    css:button[name="move"][value="p"]
    Wait Until Page Contains    Pelaaja 1 voitti pelin!    timeout=5s
    Page Should Contain    Kiitos!
    Page Should Contain    Pelitilanne: 4 - 2
    Page Should Not Contain Element    css:button[name="move"]
    Wait Until Element Is Visible    css:[data-arena-p1="p"]    timeout=5s
    Wait Until Element Is Visible    css:[data-arena-p2="k"]    timeout=5s
    Element Should Be Visible    css:[data-history-round="6"]

*** Keywords ***
Start Server And Browser
    ${url}=    Start App Server
    Set Suite Variable    ${BASE_URL}    ${url}
    Open Browser    ${BASE_URL}    headlessfirefox
    Set Window Size    1280    900

Stop Browser And Server
    Close All Browsers
    Stop App Server

Reset To Home Page
    Delete All Cookies
    Go To    ${BASE_URL}

Verify Hand Gesture Images Loaded
    Verify Images Loaded    css:.move-card img    3

Verify Images Loaded
    [Arguments]    ${selector}    ${expected_count}
    @{images}=    Get WebElements    ${selector}
    Length Should Be    ${images}    ${expected_count}
    FOR    ${img}    IN    @{images}
        ${loaded}=    Execute Javascript    return arguments[0].complete && arguments[0].naturalWidth > 0;    ARGUMENTS    ${img}
        Should Be True    ${loaded}
    END
