import stanza
def setup_stanza_offline():
    print("Downloading English rules")
    stanza.download('en')
    print("Downloading Urdu rules")
    stanza.download('ur')
    stanza.download('ar') # Arabic
    #stanza.download('zh') # Chinese
    print("\nAll done! Stanza Is Now Ready To Work Completely Offline.")

if __name__ == "__main__":
    setup_stanza_offline()